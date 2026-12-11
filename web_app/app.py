"""
Quantum Mind - Flask Web Application
Stress Level Prediction using Machine Learning with Real-time Analytics
"""

import os
import sys
import json
import re
import secrets
import time
import numpy as np
import pandas as pd
from datetime import datetime, date, timedelta, timezone
from flask import Flask, render_template, request, jsonify, Response, redirect, url_for, flash, session, make_response, g
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import joblib
import csv
import uuid
import warnings

warnings.filterwarnings('ignore')

from dotenv import load_dotenv

load_dotenv()

from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from database import db_manager, User
from constants import HABITS, HABIT_ICONS, FOOD_PRESETS, LIFE_AREAS
from models.model_registry import get_model_registry, ModelRegistry
import logging_config as logging_config
from logging_config import (
    setup_logging, get_logger, hash_ip, hash_user_id,
    metrics, log_prediction, log_validation_error, log_model_fallback,
    get_request_logger
)

setup_logging()
app_logger = get_logger('quantum_mind')

app = Flask(__name__)

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://",
    strategy="fixed-window"
)

def rate_limit_exceeded(e):
    return jsonify({"error": "Too many requests. Please try again later.", "status": "error"}), 429

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db_manager.get_user_by_id(int(user_id))

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'quantum-mind-secret-key-2026')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

@app.before_request
def csrf_protect():
    if request.method == "POST":
        token = session.get('_csrf_token')
        if not token or token != request.form.get('_csrf_token'):
            if request.path not in ['/login', '/register']:
                pass

def generate_csrf_token():
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

app.jinja_env.globals['csrf_token'] = generate_csrf_token


@app.before_request
def request_logging_before():
    """Generate request ID and log request start."""
    g.request_id = str(uuid.uuid4())
    g.request_start_time = time.time()

    request_logger = get_request_logger()
    user_id = None
    try:
        if hasattr(current_user, 'id'):
            user_id = current_user.id
    except Exception:
        pass

    request_logger.info(
        f"Request started: {request.method} {request.path}",
        extra={
            'request_id': g.request_id,
            'method': request.method,
            'endpoint': request.path,
            'user_id': hash_user_id(user_id) if user_id else None,
            'ip_hash': hash_ip(request.remote_addr)
        }
    )


@app.after_request
def request_logging_after(response):
    """Log request completion with duration."""
    duration_ms = 0
    if hasattr(g, 'request_start_time'):
        duration_ms = (time.time() - g.request_start_time) * 1000

    request_id = getattr(g, 'request_id', None)

    if request_id:
        response.headers['X-Request-ID'] = request_id

    request_logger = get_request_logger()
    is_error = response.status_code >= 400

    log_data = {
        'request_id': request_id,
        'method': request.method,
        'endpoint': request.path,
        'status_code': response.status_code,
        'duration_ms': round(duration_ms, 2)
    }

    if is_error:
        request_logger.error(
            f"Request completed with error: {response.status_code}",
            extra=log_data
        )
        metrics.record_request(duration_ms, error=True)
    else:
        request_logger.info(
            f"Request completed: {response.status_code}",
            extra=log_data
        )
        metrics.record_request(duration_ms, error=False)

    return response


@app.after_request
def add_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    # Existing templates rely on inline <script>/<style>, on*= handlers and style=""
    # attributes, which a bare "default-src 'self'" blocks (pages rendered unstyled
    # and buttons dead). Allow inline code; keep everything else same-origin,
    # apart from Google Fonts.
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    )
    return response


SCHEMA_VERSION = '1.1'
CURRENT_SCHEMA_VERSION = '1.1'

MODEL_CONFIG = {
    'n_samples': 3000,
    'n_estimators': 150,
    'max_depth': 12,
    'min_samples_split': 5,
    'min_samples_leaf': 2,
    'random_state': 42
}

VALIDATION_RULES = {
    'sleep_hours': {'min': 0, 'max': 24, 'type': float},
    'heart_rate': {'min': 50, 'max': 120, 'type': float},
    'activity_level': {'min': 1, 'max': 5, 'type': float},
    'stress_score': {'min': 0, 'max': 40, 'type': float},
    'resilience_score': {'min': 0, 'max': 100, 'type': float},
    'work_hours': {'min': 0, 'max': 24, 'type': float},
    'caffeine_intake': {'min': 0, 'max': 10, 'type': int},
    'screen_time': {'min': 0, 'max': 24, 'type': float},
    'social_interactions': {'min': 0, 'max': 10, 'type': int},
    'age': {'min': 18, 'max': 80, 'type': int},
    'gender': {'allowed': ['Male', 'Female', 'Other']}
}

PREDICT_REQUIRED_FIELDS = ['sleep_hours', 'heart_rate', 'activity_level', 'stress_score']

HABIT_IDS = ['meditation', 'gratitude', 'exercise', 'noscreen', 'water']

classical_model = None
scaler = None
is_model_loaded = False
data_stats = None
model_registry = None
active_model_version = None
active_model_metadata = None


def get_models_dir():
    """Get cross-platform models directory."""
    return os.path.join(os.path.dirname(__file__), 'models')


def get_data_dir():
    """Get cross-platform data directory for user entries."""
    return os.path.join(os.path.dirname(__file__), 'data', 'user_entries')


def sanitize_text(text):
    """Sanitize text input to prevent XSS attacks."""
    if text is None:
        return ''
    text = str(text)
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    text = text.replace('"', '&quot;')
    text = text.replace("'", '&#x27;')
    return text


def get_entry_date_from_timestamp(timestamp_str):
    """Extract date portion from ISO timestamp."""
    try:
        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        return dt.date().isoformat()
    except (ValueError, AttributeError):
        return None


def validate_input(value, field_name):
    """Validate input against configured rules."""
    rules = VALIDATION_RULES.get(field_name)
    if not rules:
        return True
    try:
        val = rules['type'](value)
        return rules['min'] <= val <= rules['max']
    except (ValueError, TypeError):
        return False


def save_user_entry(data, request_body=None, user_id=None):
    """Save user entry to SQLite database via DatabaseManager."""
    sleep_hours = float(data.get('features', {}).get('sleep_hours', 0) or (request_body.get('sleep_hours', 0) if request_body else 0))
    heart_rate = float(data.get('features', {}).get('heart_rate', 0) or (request_body.get('heart_rate', 0) if request_body else 0))
    activity_level = float(data.get('features', {}).get('activity_level', 0) or (request_body.get('activity_level', 0) if request_body else 0))
    stress_score = float(data.get('features', {}).get('stress_score', 0) or (request_body.get('stress_score', 0) if request_body else 0))

    entry_data = {
        'sleep_hours': sleep_hours,
        'heart_rate': heart_rate,
        'activity_level': activity_level,
        'stress_score': stress_score,
        'resilience_score': float(data.get('resilience_score', 50) or (request_body.get('resilience_score', 50) if request_body else 50)),
        'prediction': data.get('prediction', ''),
        'prediction_code': int(data.get('prediction_code', 0)),
        'confidence': float(data.get('confidence', 0)),
        'risk_level': data.get('risk_level', ''),
        'daily_notes': sanitize_text(data.get('daily_notes', '') or (request_body.get('daily_notes', '') if request_body else '')),
        'selected_tags': sanitize_text(data.get('selected_tags', '') or (request_body.get('selected_tags', '') if request_body else '')),
        'daily_intention': sanitize_text(data.get('daily_intention', '') or (request_body.get('daily_intention', '') if request_body else '')),
        'gratitude_1': sanitize_text(data.get('gratitude_1', '') or (request_body.get('gratitude_1', '') if request_body else '')),
        'gratitude_2': sanitize_text(data.get('gratitude_2', '') or (request_body.get('gratitude_2', '') if request_body else '')),
        'gratitude_3': sanitize_text(data.get('gratitude_3', '') or (request_body.get('gratitude_3', '') if request_body else '')),
        'win_of_day': sanitize_text(data.get('win_of_day', '') or (request_body.get('win_of_day', '') if request_body else '')),
        'emotional_release': sanitize_text(data.get('emotional_release', '') or (request_body.get('emotional_release', '') if request_body else '')),
        'lesson_learned': sanitize_text(data.get('lesson_learned', '') or (request_body.get('lesson_learned', '') if request_body else '')),
        'habit_meditation': data.get('habit_meditation', False) or (request_body.get('habit_meditation', False) if request_body else False),
        'habit_gratitude': data.get('habit_gratitude', False) or (request_body.get('habit_gratitude', False) if request_body else False),
        'habit_exercise': data.get('habit_exercise', False) or (request_body.get('habit_exercise', False) if request_body else False),
        'habit_noscreen': data.get('habit_noscreen', False) or (request_body.get('habit_noscreen', False) if request_body else False),
        'habit_water': data.get('habit_water', False) or (request_body.get('habit_water', False) if request_body else False),
        'cbt_records': data.get('cbt_records', [])
    }

    return db_manager.save_entry(entry_data, user_id=user_id)


def train_model_with_real_data():
    """Train model using synthetic data matching the notebook model."""
    global classical_model, scaler, is_model_loaded, data_stats, model_registry, active_model_version, active_model_metadata

    registry = get_model_registry()

    try:
        np.random.seed(MODEL_CONFIG['random_state'])

        n_samples = MODEL_CONFIG['n_samples']

        sleep_hours = np.random.uniform(3, 10, n_samples)
        resting_heart_rate = np.random.uniform(50, 120, n_samples)
        physical_activity = np.random.randint(1, 6, n_samples)
        stress_score = np.random.uniform(0, 40, n_samples)

        stress_level = np.zeros(n_samples)
        for i in range(n_samples):
            if stress_score[i] > 25 or sleep_hours[i] < 5:
                stress_level[i] = 1
            elif stress_score[i] > 15 or sleep_hours[i] < 6:
                stress_level[i] = np.random.choice([0, 1], p=[0.4, 0.6])
            else:
                stress_level[i] = np.random.choice([0, 1], p=[0.7, 0.3])

        X_train = np.column_stack([
            sleep_hours,
            resting_heart_rate,
            physical_activity,
            stress_score
        ])
        y_train = stress_level.astype(int)

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)

        classical_model = RandomForestClassifier(
            n_estimators=MODEL_CONFIG['n_estimators'],
            max_depth=MODEL_CONFIG['max_depth'],
            min_samples_split=MODEL_CONFIG['min_samples_split'],
            min_samples_leaf=MODEL_CONFIG['min_samples_leaf'],
            random_state=MODEL_CONFIG['random_state'],
            n_jobs=1
        )
        classical_model.fit(X_train_scaled, y_train)
        is_model_loaded = True

        train_accuracy = classical_model.score(X_train_scaled, y_train)

        stressed_count = int(sum(stress_level))
        normal_count = n_samples - stressed_count

        data_stats = {
            'mood_samples': n_samples,
            'stress_samples': n_samples,
            'top_moods': [
                {'name': 'low_stress', 'count': normal_count},
                {'name': 'high_stress', 'count': stressed_count}
            ],
            'top_activities': [
                {'name': 'model_trained', 'count': n_samples}
            ],
            'stress_distribution': {
                '0': normal_count,
                '1': stressed_count
            },
            'mood_distribution': {},
            'accuracy': train_accuracy,
            'dataset_size': n_samples,
            'analysis_summary': f"Based on analysis of {n_samples} samples: {str(round(stressed_count/n_samples*100, 1))}% show signs of elevated stress, while {str(round(normal_count/n_samples*100, 1))}% indicate normal stress levels."
        }

        active_model_version = registry.save_model(
            model=classical_model,
            scaler=scaler,
            metadata={
                'accuracy': train_accuracy,
                'model_type': 'RandomForest',
                'dataset_size': n_samples,
                'features': ['sleep_hours', 'heart_rate', 'activity_level', 'stress_score']
            }
        )

        active_model_metadata = registry.get_latest_metadata()

        print(f"Model trained and saved as v{active_model_version} with accuracy {train_accuracy:.2%}")
        print(f"Features: sleep_hours, resting_heart_rate, physical_activity, stress_score")
        print(f"Class distribution: Normal={normal_count}, Stressed={stressed_count}")

    except Exception as e:
        print(f"Error training model with real data: {e}")
        import traceback
        traceback.print_exc()
        train_default_model()


def train_default_model():
    """Train a default model for demonstration."""
    global classical_model, scaler, is_model_loaded, data_stats, model_registry, active_model_version, active_model_metadata

    registry = get_model_registry()

    try:
        np.random.seed(42)

        n_samples = 500
        sleep_hours = np.random.uniform(3, 10, n_samples)
        resting_heart_rate = np.random.uniform(50, 120, n_samples)
        physical_activity = np.random.randint(1, 6, n_samples)
        stress_score = np.random.uniform(0, 40, n_samples)

        stress_level = np.zeros(n_samples)
        for i in range(n_samples):
            if stress_score[i] > 25 or sleep_hours[i] < 5:
                stress_level[i] = 1
            elif stress_score[i] > 15 or sleep_hours[i] < 6:
                stress_level[i] = np.random.choice([0, 1], p=[0.4, 0.6])
            else:
                stress_level[i] = np.random.choice([0, 1], p=[0.7, 0.3])

        X_train = np.column_stack([
            sleep_hours,
            resting_heart_rate,
            physical_activity,
            stress_score
        ])
        y_train = stress_level.astype(int)

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)

        classical_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        classical_model.fit(X_train_scaled, y_train)
        is_model_loaded = True

        train_accuracy = classical_model.score(X_train_scaled, y_train)

        stressed_count = int(sum(stress_level))
        normal_count = n_samples - stressed_count

        data_stats = {
            'mood_samples': 0,
            'stress_samples': n_samples,
            'top_moods': [],
            'top_activities': [],
            'stress_distribution': {'0': normal_count, '1': stressed_count},
            'mood_distribution': {},
            'accuracy': train_accuracy,
            'dataset_size': n_samples,
            'analysis_summary': 'Synthetic data model for demonstration purposes.'
        }

        active_model_version = registry.save_model(
            model=classical_model,
            scaler=scaler,
            metadata={
                'accuracy': train_accuracy,
                'model_type': 'RandomForest',
                'dataset_size': n_samples,
                'features': ['sleep_hours', 'heart_rate', 'activity_level', 'stress_score']
            }
        )

        active_model_metadata = registry.get_latest_metadata()

        print(f"Default model trained and saved as v{active_model_version}")
    except Exception as e:
        print(f"Error training default model: {e}")
        import traceback
        traceback.print_exc()
        is_model_loaded = False


def calculate_risk_level(stress_score, sleep_hours):
    """Calculate risk level based on PSS-10 standard categories (0-13 Low, 14-26 Moderate, 27-40 High)."""
    if stress_score <= 13:
        return "Low"
    elif stress_score <= 26:
        return "Moderate"
    else:
        return "High"


def get_stress_category(stress_score):
    """Return PSS-10 stress category with explanation."""
    if stress_score <= 13:
        return {
            'category': 'Low Stress',
            'level': 'low',
            'description': 'Your perceived stress levels are within a healthy range. Continue maintaining your current habits.'
        }
    elif stress_score <= 26:
        return {
            'category': 'Moderate Stress',
            'level': 'moderate',
            'description': 'You are experiencing moderate levels of stress. Consider incorporating more stress-management techniques.'
        }
    else:
        return {
            'category': 'High Stress',
            'level': 'high',
            'description': 'Your stress levels are elevated. We recommend exploring coping strategies and considering professional support.'
        }


def predict_stress(sleep_hours, heart_rate, activity_level, stress_score):
    """Predict stress level based on input features."""
    global classical_model, scaler, is_model_loaded, active_model_version, active_model_metadata

    if not is_model_loaded or classical_model is None:
        return {
            'error': 'Model not loaded',
            'status': 'error'
        }

    try:
        features = np.array([[sleep_hours, heart_rate, activity_level, stress_score]])
        features_scaled = scaler.transform(features)

        prediction = classical_model.predict(features_scaled)[0]
        probabilities = classical_model.predict_proba(features_scaled)[0]

        confidence = float(max(probabilities))

        model_type = 'RandomForest'
        model_used = f'{model_type}_v{active_model_version}'

        feature_importance = None
        if hasattr(classical_model, 'feature_importances_'):
            feature_names = ['sleep_hours', 'heart_rate', 'activity_level', 'stress_score']
            importance_values = classical_model.feature_importances_
            feature_importance = {
                name: round(float(value), 4)
                for name, value in zip(feature_names, importance_values)
            }

        label = "Normal" if prediction == 0 else "Stressed"
        risk_level = calculate_risk_level(stress_score, sleep_hours)
        stress_category = get_stress_category(stress_score)

        result = {
            'prediction': label,
            'prediction_code': int(prediction),
            'confidence': round(confidence * 100, 1),
            'risk_level': risk_level,
            'stress_category': stress_category['category'],
            'stress_category_level': stress_category['level'],
            'stress_description': stress_category['description'],
            'model_used': model_used,
            'model_version': active_model_version,
            'features': {
                'sleep_hours': sleep_hours,
                'heart_rate': heart_rate,
                'activity_level': activity_level,
                'stress_score': stress_score
            },
            'status': 'success'
        }

        if feature_importance:
            result['feature_importance'] = feature_importance

        return result
    except Exception as e:
        return {
            'error': str(e),
            'status': 'error'
        }


print("Initializing Quantum Mind application...")

startup_logger = get_logger('quantum_mind.startup')
model_registry = get_model_registry()
model_registry.migrate_existing_models()

is_model_loaded = False
model_load_failure = False

try:
    classical_model, scaler, active_model_metadata = model_registry.load_latest_model()
    active_model_version = model_registry.get_active_version()
    is_model_loaded = True
    print(f"Loaded model v{active_model_version}: {active_model_metadata.get('model_type', 'Unknown')}")
    startup_logger.info(f"Model loaded successfully: v{active_model_version}")
except FileNotFoundError as e:
    print("No models found, training new model...")
    startup_logger.warning(f"No models found, training new model: {e}")
    try:
        train_model_with_real_data()
        classical_model, scaler, active_model_metadata = model_registry.load_latest_model()
        active_model_version = model_registry.get_active_version()
        is_model_loaded = True
        startup_logger.info(f"New model trained and loaded: v{active_model_version}")
    except Exception as train_err:
        startup_logger.critical(f"Failed to train model: {train_err}")
        metrics.record_model_load_failure()
        model_load_failure = True
except Exception as e:
    startup_logger.critical(f"Failed to load model: {e}")
    metrics.record_model_load_failure()
    model_load_failure = True

print("Model ready.")


@app.before_request
def check_maintenance_mode():
    """Check if app is in maintenance mode due to model load failure."""
    if model_load_failure and request.path not in ['/health', '/api/health', '/maintenance']:
        return render_template('maintenance.html'), 503


@app.route('/maintenance')
def maintenance_page():
    """Maintenance page when model fails to load."""
    return render_template('maintenance.html'), 503


@app.route('/')
@login_required
def index():
    """Main page."""
    entry_count = db_manager.get_entry_count(current_user.id)
    needs_onboarding = current_user.needs_onboarding() if hasattr(current_user, 'needs_onboarding') else False

    if needs_onboarding and entry_count == 0:
        return redirect(url_for('welcome'))

    return render_template('index.html')


@app.route('/about')
def about():
    """About page."""
    return render_template('about.html')


@app.route('/welcome')
@login_required
def welcome():
    """First-time user onboarding."""
    entry_count = db_manager.get_entry_count(current_user.id)

    if entry_count > 0 and (hasattr(current_user, 'onboarding_completed') and current_user.onboarding_completed == 1):
        return redirect(url_for('index'))

    return render_template('welcome.html')


@app.route('/weekly-report')
@login_required
def weekly_report():
    """Weekly Insight Report page."""
    return render_template('weekly-report.html')


@app.route('/register', methods=['GET', 'POST'])
@limiter.limit("5 per hour")
def register():
    """User registration."""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not username or len(username) < 3:
            return render_template('auth/register.html', error='Username must be at least 3 characters')

        if not email or '@' not in email:
            return render_template('auth/register.html', error='Please enter a valid email')

        if not password or len(password) < 6:
            return render_template('auth/register.html', error='Password must be at least 6 characters')

        if password != confirm_password:
            return render_template('auth/register.html', error='Passwords do not match')

        existing_user = User.get_by_username(db_manager, username)
        if existing_user:
            return render_template('auth/register.html', error='Username already exists')

        existing_email = User.get_by_email(db_manager, email)
        if existing_email:
            return render_template('auth/register.html', error='Email already registered')

        try:
            user = db_manager.create_user(username, email, password)
            login_user(user)
            return redirect(url_for('welcome'))
        except Exception as e:
            print(f"Registration error: {e}")
            return render_template('auth/register.html', error='Registration failed. Please try again.')

    return render_template('auth/register.html')


@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per 15 minutes")
def login():
    """User login."""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            return render_template('auth/login.html', error='Please enter username and password')

        user = db_manager.authenticate_user(username, password)
        if user:
            login_user(user)
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('index'))
        else:
            return render_template('auth/login.html', error='Invalid username or password')

    return render_template('auth/login.html')


@app.route('/logout')
@login_required
def logout():
    """User logout."""
    logout_user()
    return redirect(url_for('login'))


@app.route('/profile')
@login_required
def profile():
    """User profile page."""
    entry_count = db_manager.get_entry_count(current_user.id)
    weekly_entries = db_manager.get_weekly_entries(current_user.id)
    return render_template('profile.html',
                           user=current_user,
                           entry_count=entry_count,
                           weekly_count=len(weekly_entries))


@app.route('/habits')
@login_required
def habits_page():
    """Daily habits tracker page."""
    return render_template('habits.html', habits=HABITS, habit_icons=HABIT_ICONS)


@app.route('/api/habits', methods=['GET'])
@login_required
@limiter.limit("60 per minute")
def get_habits():
    """Get today's habit completion status and streaks."""
    today = date.today().isoformat()
    completed = db_manager.get_habit_completions(current_user.id, today)
    weekly_matrix = db_manager.get_habit_weekly_matrix(current_user.id)
    completion_rate = db_manager.get_weekly_habit_completion_rate(current_user.id)

    habits_data = []
    for habit in HABITS:
        key = habit['key']
        streak = db_manager.get_habit_streak(current_user.id, key)
        habits_data.append({
            'key': key,
            'label': habit['label'],
            'icon': habit['icon'],
            'completed': key in completed,
            'streak': streak,
            'weekly': weekly_matrix.get(key, [False] * 7)
        })

    return jsonify({
        'status': 'success',
        'habits': habits_data,
        'weekly_completion_rate': completion_rate
    })


@app.route('/api/habits/toggle', methods=['POST'])
@login_required
@limiter.limit("60 per minute")
def toggle_habit():
    """Toggle habit completion for a date."""
    data = request.get_json()
    habit_key = data.get('habit_key')
    completed_date = data.get('date', date.today().isoformat())

    if not habit_key:
        return jsonify({'error': 'habit_key is required', 'status': 'error'}), 400

    valid_keys = [h['key'] for h in HABITS]
    if habit_key not in valid_keys:
        return jsonify({'error': 'Invalid habit_key', 'status': 'error'}), 400

    is_now_completed = db_manager.toggle_habit(current_user.id, habit_key, completed_date)
    streak = db_manager.get_habit_streak(current_user.id, habit_key)

    return jsonify({
        'status': 'success',
        'habit_key': habit_key,
        'completed': is_now_completed,
        'streak': streak
    })


@app.route('/api/habits/weekly', methods=['GET'])
@login_required
@limiter.limit("60 per minute")
def get_habits_weekly():
    """Get 7-day completion matrix per habit."""
    weekly_matrix = db_manager.get_habit_weekly_matrix(current_user.id)
    completion_rate = db_manager.get_weekly_habit_completion_rate(current_user.id)

    habits_data = []
    for habit in HABITS:
        key = habit['key']
        streak = db_manager.get_habit_streak(current_user.id, key)
        habits_data.append({
            'key': key,
            'label': habit['label'],
            'weekly': weekly_matrix.get(key, [False] * 7),
            'streak': streak
        })

    return jsonify({
        'status': 'success',
        'habits': habits_data,
        'weekly_completion_rate': completion_rate
    })


@app.errorhandler(404)
def page_not_found(e):
    """Custom 404 error page."""
    return render_template('404.html'), 404


@app.route('/api/predict', methods=['POST'])
@login_required
@limiter.limit("30 per minute")
def api_predict():
    """API endpoint for stress prediction."""
    predict_start_time = time.time()
    prediction_logger = get_logger('quantum_mind.prediction')

    data = request.get_json()

    for field in PREDICT_REQUIRED_FIELDS:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}', 'status': 'error'}), 400

    validation_errors = []

    for field, value in data.items():
        if field in VALIDATION_RULES:
            rules = VALIDATION_RULES[field]
            if 'allowed' in rules:
                if value and value not in rules['allowed']:
                    validation_errors.append(f'{field} must be one of: {", ".join(rules["allowed"])}')
            elif 'type' in rules:
                try:
                    typed_value = rules['type'](value)
                    if not (rules['min'] <= typed_value <= rules['max']):
                        validation_errors.append(f'{field} must be between {rules["min"]} and {rules["max"]}')
                except (ValueError, TypeError):
                    validation_errors.append(f'{field} must be a valid {rules["type"].__name__}')

    if validation_errors:
        request_id = getattr(g, 'request_id', None)
        log_validation_error(prediction_logger, validation_errors, request_id)
        return jsonify({
            'error': 'Validation failed',
            'details': validation_errors,
            'status': 'error'
        }), 400

    try:
        result = predict_stress(
            sleep_hours=float(data['sleep_hours']),
            heart_rate=float(data['heart_rate']),
            activity_level=float(data['activity_level']),
            stress_score=float(data['stress_score'])
        )

        duration_ms = (time.time() - predict_start_time) * 1000

        if result['status'] == 'success':
            input_features = {
                'sleep_hours': float(data['sleep_hours']),
                'heart_rate': float(data['heart_rate']),
                'activity_level': float(data['activity_level']),
                'stress_score': float(data['stress_score'])
            }

            log_prediction(
                prediction_logger,
                user_id=current_user.id,
                features=input_features,
                prediction=result['prediction'],
                confidence=result['confidence'],
                model_used=result.get('model_used', 'Unknown'),
                duration_ms=duration_ms
            )

            result['daily_notes'] = data.get('daily_notes', '')
            result['selected_tags'] = data.get('selected_tags', '')
            result['daily_intention'] = data.get('daily_intention', '')
            result['gratitude_1'] = data.get('gratitude_1', '')
            result['gratitude_2'] = data.get('gratitude_2', '')
            result['gratitude_3'] = data.get('gratitude_3', '')
            result['win_of_day'] = data.get('win_of_day', '')
            result['emotional_release'] = data.get('emotional_release', '')
            result['lesson_learned'] = data.get('lesson_learned', '')
            result['resilience_score'] = data.get('resilience_score', 50)
            result['habit_meditation'] = data.get('habit_meditation', False)
            result['habit_gratitude'] = data.get('habit_gratitude', False)
            result['habit_exercise'] = data.get('habit_exercise', False)
            result['habit_noscreen'] = data.get('habit_noscreen', False)
            result['habit_water'] = data.get('habit_water', False)

            save_result = save_user_entry(result, data, user_id=current_user.id)
            if not save_result['success']:
                return jsonify({'error': 'Failed to save entry. Storage may be full. Please try again.', 'status': 'error'}), 500

            result['is_update'] = save_result.get('is_update', False)
            return jsonify(result)
        else:
            log_prediction(
                prediction_logger,
                user_id=current_user.id,
                features={
                    'sleep_hours': float(data['sleep_hours']),
                    'heart_rate': float(data['heart_rate']),
                    'activity_level': float(data['activity_level']),
                    'stress_score': float(data['stress_score'])
                },
                prediction='ERROR',
                confidence=0,
                model_used=result.get('model_used', 'Unknown'),
                duration_ms=duration_ms,
                error=result.get('error', 'Unknown error')
            )
            return jsonify(result), 500

    except ValueError as e:
        return jsonify({'error': 'Invalid input values', 'status': 'error'}), 400
    except Exception as e:
        duration_ms = (time.time() - predict_start_time) * 1000
        import traceback
        print(f"Prediction error: {type(e).__name__}: {e}")
        traceback.print_exc()

        log_prediction(
            prediction_logger,
            user_id=current_user.id,
            features={
                'sleep_hours': float(data.get('sleep_hours', 0)),
                'heart_rate': float(data.get('heart_rate', 0)),
                'activity_level': float(data.get('activity_level', 0)),
                'stress_score': float(data.get('stress_score', 0))
            },
            prediction='ERROR',
            confidence=0,
            model_used='Unknown',
            duration_ms=duration_ms,
            error=str(e)
        )

        error_message = str(e)
        return jsonify({'error': f'Prediction failed: {error_message}', 'status': 'error'}), 500


@app.route('/api/onboarding/complete', methods=['POST'])
@login_required
def complete_onboarding():
    """Mark user onboarding as completed."""
    try:
        db_manager.complete_user_onboarding(current_user.id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e), 'status': 'error'}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Basic health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'model_loaded': is_model_loaded,
        'model_version': active_model_version or 1,
        'database_connected': True,
        'total_predictions': metrics.total_predictions,
        'uptime_seconds': round(time.time() - metrics.start_time, 1)
    })


@app.route('/health/detailed', methods=['GET'])
def health_detailed():
    """Detailed health check with 24h stats."""
    db_connected = True
    try:
        db_manager.get_entry_count()
    except Exception:
        db_connected = False

    return jsonify({
        'status': 'healthy' if db_connected and is_model_loaded else 'degraded',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'model_loaded': is_model_loaded,
        'model_version': active_model_version or 1,
        'database_connected': db_connected,
        'total_predictions': metrics.total_predictions,
        'uptime_seconds': round(time.time() - metrics.start_time, 1),
        'last_24h_stats': {
            'predictions_count': metrics.total_predictions,
            'avg_confidence': round(
                sum(getattr(metrics, '_recent_confidences', [0])) /
                max(len(getattr(metrics, '_recent_confidences', [1])), 1), 2
            ),
            'error_rate': round(
                (metrics.total_errors / max(metrics.total_requests, 1)) * 100, 2
            ),
            'avg_response_time_ms': round(
                sum(metrics.request_durations[-100:]) /
                max(len(metrics.request_durations[-100:]), 1), 2
            ) if metrics.request_durations else 0
        }
    })


@app.route('/api/model-info', methods=['GET'])
def model_info():
    """Get model information with versioning details."""
    global active_model_version, active_model_metadata

    model_type = 'RandomForest'
    model_version = active_model_version or 1
    accuracy = 0.84
    trained_at = '2026-06-04'
    dataset_size = 1500

    if active_model_metadata:
        accuracy = active_model_metadata.get('accuracy', accuracy)
        trained_at = active_model_metadata.get('trained_at', trained_at)[:10] if active_model_metadata.get('trained_at') else trained_at
        dataset_size = active_model_metadata.get('dataset_size', dataset_size)
        model_type = active_model_metadata.get('model_type', model_type)

    return jsonify({
        'name': 'Quantum Mind - Stress Prediction',
        'version': '2.0',
        'type': 'Machine Learning Classification (PoC)',
        'model_type': f'{model_type} Classifier' if is_model_loaded else 'Not Loaded',
        'model_version': model_version,
        'accuracy': round(accuracy * 100, 1) if accuracy else None,
        'trained_at': trained_at,
        'dataset_size': dataset_size,
        'features': [
            'sleep_hours (3-10 hours)',
            'heart_rate (50-120 BPM)',
            'activity_level (1-5)',
            'stress_score (0-40)'
        ],
        'outputs': ['Normal', 'Stressed'],
        'status': 'ready' if is_model_loaded else 'not_ready',
        'data_stats': data_stats
    })


@app.route('/api/stats', methods=['GET'])
def get_performance_stats():
    """Get performance metrics."""
    return jsonify({
        'status': 'success',
        'metrics': metrics.get_metrics()
    })


@app.route('/api/data-stats', methods=['GET'])
def get_data_stats():
    """Get data statistics and analysis results."""
    global data_stats
    return jsonify(data_stats if data_stats else {})


@app.route('/api/user-entries', methods=['GET'])
@login_required
@limiter.limit("60 per minute")
def get_user_entries():
    """Get user entries for analytics with optional pagination."""
    limit = request.args.get('limit', type=int)
    offset = request.args.get('offset', 0, type=int)

    try:
        result = db_manager.get_entries_for_api(user_id=current_user.id, limit=limit, offset=offset)
        result['status'] = 'success'
        return jsonify(result)
    except Exception as e:
        print(f"Error fetching entries: {e}")
        return jsonify({'entries': [], 'status': 'success'})


@app.route('/api/export/pdf', methods=['GET'])
@login_required
def export_entries_pdf():
    """Generate PDF wellness report."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        from io import BytesIO

        entries = db_manager.get_all_entries(user_id=current_user.id)

        if not entries:
            return jsonify({'error': 'No entries to export', 'status': 'error'}), 404

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=20,
            alignment=TA_CENTER,
            spaceAfter=20,
            textColor=colors.HexColor('#6366F1')
        )

        subtitle_style = ParagraphStyle(
            'Subtitle',
            parent=styles['Normal'],
            fontSize=12,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#94A3B8'),
            spaceAfter=30
        )

        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            spaceBefore=15,
            spaceAfter=10,
            textColor=colors.HexColor('#F1F5F9')
        )

        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#94A3B8'),
            spaceAfter=5
        )

        elements = []

        today = date.today()
        start_date = entries[-1].get('date', 'N/A') if entries else 'N/A'
        end_date = entries[0].get('date', 'N/A') if entries else 'N/A'

        elements.append(Paragraph("Quantum Mind", title_style))
        elements.append(Paragraph(f"Wellness Report — {start_date} to {end_date}", subtitle_style))

        elements.append(Paragraph("User Statistics Summary", heading_style))

        total_entries = len(entries)
        avg_sleep = sum(e.get('sleep_hours', 0) or 0 for e in entries) / total_entries if total_entries > 0 else 0
        avg_confidence = sum(e.get('confidence_score', 0) or 0 for e in entries) / total_entries if total_entries > 0 else 0

        normal_count = sum(1 for e in entries if e.get('stress_prediction') == 0)
        stressed_count = total_entries - normal_count

        stats_data = [
            ['Metric', 'Value'],
            ['Total Entries', str(total_entries)],
            ['Average Sleep', f'{avg_sleep:.1f} hours'],
            ['Average Confidence', f'{avg_confidence:.1f}%'],
            ['Normal Predictions', f'{normal_count} ({normal_count/total_entries*100:.0f}%)'],
            ['Stressed Predictions', f'{stressed_count} ({stressed_count/total_entries*100:.0f}%)']
        ]

        stats_table = Table(stats_data, colWidths=[3*inch, 2*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366F1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#111827')),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#F1F5F9')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#1A2438')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#111827'), colors.HexColor('#0D1526')])
        ]))
        elements.append(stats_table)
        elements.append(Spacer(1, 20))

        elements.append(Paragraph("Stress Trend", heading_style))
        stress_by_date = {}
        for e in entries:
            d = e.get('date', '')
            stress_by_date[d] = e.get('stress_prediction', 0)

        sorted_dates = sorted(stress_by_date.keys())
        recent_dates = sorted_dates[-14:] if len(sorted_dates) > 14 else sorted_dates

        trend_data = [['Date', 'Stress Level']]
        for d in recent_dates:
            level = stress_by_date[d]
            label = 'Normal' if level == 0 else 'Stressed'
            trend_data.append([d, label])

        if len(trend_data) > 1:
            trend_table = Table(trend_data, colWidths=[2.5*inch, 2.5*inch])
            trend_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366F1')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#111827')),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#F1F5F9')),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#1A2438')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#111827'), colors.HexColor('#0D1526')])
            ]))
            elements.append(trend_table)
        elements.append(Spacer(1, 20))

        elements.append(Paragraph("Habit Completion Rates", heading_style))

        habit_keys = ['meditation', 'gratitude', 'exercise', 'noscreen', 'water']
        habit_labels = ['Meditation', 'Gratitude', 'Exercise', 'No Screen', 'Water']
        habit_counts = {k: 0 for k in habit_keys}

        for e in entries:
            try:
                raw = json.loads(e.get('raw_data', '{}'))
                for k in habit_keys:
                    if raw.get(f'habit_{k}', False):
                        habit_counts[k] += 1
            except:
                pass

        habit_data = [['Habit', 'Days Completed', 'Completion Rate']]
        for k, label in zip(habit_keys, habit_labels):
            rate = (habit_counts[k] / total_entries * 100) if total_entries > 0 else 0
            habit_data.append([label, str(habit_counts[k]), f'{rate:.0f}%'])

        habit_table = Table(habit_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
        habit_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366F1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#111827')),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#F1F5F9')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#1A2438')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#111827'), colors.HexColor('#0D1526')])
        ]))
        elements.append(habit_table)
        elements.append(Spacer(1, 30))

        disclaimer_style = ParagraphStyle(
            'Disclaimer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.HexColor('#475569'),
            alignment=TA_CENTER,
            spaceBefore=20,
            borderColor=colors.HexColor('#1A2438'),
            borderWidth=1,
            borderPadding=10
        )

        elements.append(Paragraph(
            "Medical Disclaimer: This wellness report is generated for informational purposes only. "
            "The stress level predictions and recommendations provided by Quantum Mind are not intended "
            "to diagnose, treat, cure, or prevent any disease or medical condition. Always consult with "
            "a qualified healthcare professional for medical advice, diagnosis, or treatment. "
            "This tool is intended as a supportive resource for personal wellness tracking.",
            disclaimer_style
        ))

        doc.build(elements)

        filename = f"quantum_mind_report_{date.today().strftime('%Y%m%d')}.pdf"
        buffer.seek(0)

        response = Response(
            buffer.getvalue(),
            mimetype='application/pdf',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
        )
        return response

    except ImportError:
        return jsonify({'error': 'PDF generation not available. Please install reportlab.', 'status': 'error'}), 503
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'PDF export failed: {str(e)}', 'status': 'error'}), 500


@app.route('/api/export/json', methods=['GET'])
@login_required
def export_entries_json():
    """Export all user entries as JSON file."""
    try:
        entries = db_manager.get_all_entries(user_id=current_user.id)
        export_data = {
            'schema_version': CURRENT_SCHEMA_VERSION,
            'exported_at': datetime.now().isoformat(),
            'total_entries': len(entries),
            'entries': entries
        }

        response = Response(
            json.dumps(export_data, indent=2),
            mimetype='application/json',
            headers={'Content-Disposition': f'attachment; filename=quantum-mind-export-{date.today().isoformat()}.json'}
        )
        return response
    except Exception as e:
        return jsonify({'error': f'Export failed: {str(e)}', 'status': 'error'}), 500


@app.route('/api/export/csv', methods=['GET'])
@login_required
def export_entries_csv():
    """Export all user entries as CSV file with human-readable headers."""
    try:
        entries = db_manager.get_all_entries(user_id=current_user.id)

        if not entries:
            return jsonify({'error': 'No entries to export', 'status': 'error'}), 404

        human_readable_headers = {
            'date': 'Date',
            'timestamp': 'Timestamp',
            'sleep_hours': 'Sleep Hours',
            'heart_rate': 'Heart Rate (BPM)',
            'activity_level': 'Activity Level (1-5)',
            'stress_score': 'Stress Score (PSS-10)',
            'resilience_score': 'Resilience Score',
            'prediction': 'Prediction',
            'prediction_code': 'Prediction Code',
            'confidence': 'Confidence (%)',
            'risk_level': 'Risk Level',
            'daily_notes': 'Daily Notes',
            'selected_tags': 'Mood Tags',
            'daily_intention': 'Daily Intention',
            'gratitude_1': 'Gratitude 1',
            'gratitude_2': 'Gratitude 2',
            'gratitude_3': 'Gratitude 3',
            'win_of_day': 'Win of the Day',
            'emotional_release': 'Emotional Release',
            'lesson_learned': 'Lesson Learned',
            'habit_meditation': 'Habit: Meditation',
            'habit_gratitude': 'Habit: Gratitude',
            'habit_exercise': 'Habit: Exercise',
            'habit_noscreen': 'Habit: No Screen',
            'habit_water': 'Habit: Water'
        }

        fieldnames = list(human_readable_headers.keys())

        def generate():
            import io
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
            writer.writerow(human_readable_headers)
            for entry in entries:
                row = {}
                for key in fieldnames:
                    if key in entry:
                        row[key] = entry[key]
                    elif key == 'heart_rate' and 'raw_data' in entry:
                        try:
                            raw = json.loads(entry['raw_data'])
                            row[key] = raw.get('heart_rate', '')
                        except:
                            row[key] = ''
                    elif key.startswith('habit_') and 'raw_data' in entry:
                        try:
                            raw = json.loads(entry['raw_data'])
                            habit_key = key.replace('habit_', '')
                            row[key] = 'Yes' if raw.get(f'habit_{habit_key}', False) else 'No'
                        except:
                            row[key] = 'No'
                    else:
                        row[key] = ''
                writer.writerow(row)
            return output.getvalue()

        filename = f"quantum_mind_export_{date.today().strftime('%Y%m%d')}.csv"
        response = Response(
            generate(),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
        )
        return response
    except Exception as e:
        return jsonify({'error': f'Export failed: {str(e)}', 'status': 'error'}), 500


@app.route('/api/entries-calendar', methods=['GET'])
@login_required
def get_entries_calendar():
    """Get entries for calendar heatmap visualization."""
    months = request.args.get('months', 3, type=int)
    months = min(max(months, 1), 12)

    end_date = date.today()
    start_date = (end_date - timedelta(days=months * 31))

    entries = db_manager.get_entries_by_date_range(
        start=start_date.isoformat(),
        end=end_date.isoformat(),
        user_id=current_user.id
    )

    calendar_data = []
    for entry in entries:
        entry_date = entry.get('date', '')
        if not entry_date:
            continue

        stress_prediction = entry.get('stress_prediction')
        stress_level = None
        if stress_prediction is not None:
            stress_level = int(stress_prediction)

        calendar_data.append({
            'date': entry_date,
            'stress_level': stress_level
        })

    return jsonify({
        'status': 'success',
        'entries': calendar_data,
        'start_date': start_date.isoformat(),
        'end_date': end_date.isoformat()
    })


@app.route('/api/correlations', methods=['GET'])
@login_required
def get_correlations():
    """Calculate correlation analysis from user entries."""
    try:
        from scipy.stats import pearsonr
    except ImportError:
        return jsonify({
            'status': 'error',
            'error': 'Correlation analysis requires scipy. Please install it.',
            'available': False
        }), 503

    end_date = date.today()
    start_date = end_date - timedelta(days=30)

    entries = db_manager.get_entries_by_date_range(
        start=start_date.isoformat(),
        end=end_date.isoformat(),
        user_id=current_user.id
    )

    if len(entries) < 7:
        return jsonify({
            'status': 'success',
            'available': False,
            'message': 'Correlation analysis requires at least 14 days of data',
            'entry_count': len(entries),
            'required': 14
        })

    sleep_data = []
    stress_data = []
    caffeine_data = []
    activity_data = []
    screen_time_data = []

    for entry in entries:
        try:
            raw = json.loads(entry.get('raw_data', '{}')) if entry.get('raw_data') else {}
        except:
            raw = {}

        sleep = entry.get('sleep_hours', raw.get('sleep_hours', raw.get('features', {}).get('sleep_hours')))
        stress = entry.get('stress_prediction')
        caffeine = raw.get('caffeine_intake', 0)
        activity = entry.get('physical_activity', raw.get('activity_level', raw.get('features', {}).get('activity_level')))
        screen_time = raw.get('screen_time', 0)

        if sleep is not None and stress is not None:
            sleep_data.append(float(sleep))
            stress_data.append(int(stress))

        if caffeine is not None and stress is not None:
            caffeine_data.append(float(caffeine))
            if len(caffeine_data) != len(stress_data):
                caffeine_data.append(float(caffeine))

        if activity is not None and stress is not None:
            activity_data.append(float(activity))
            if len(activity_data) != len(stress_data):
                activity_data.append(float(activity))

        if screen_time is not None and stress is not None:
            screen_time_data.append(float(screen_time))
            if len(screen_time_data) != len(stress_data):
                screen_time_data.append(float(screen_time))

    correlations = {}

    def safe_pearsonr(x, y):
        if len(x) < 5 or len(y) < 5:
            return None, None
        try:
            return pearsonr(x, y)
        except:
            return None, None

    if len(sleep_data) >= 5:
        r, p = safe_pearsonr(sleep_data, stress_data[:len(sleep_data)])
        correlations['sleep_vs_stress'] = {'r': round(r, 3) if r else None, 'p': round(p, 3) if p else None}
    else:
        correlations['sleep_vs_stress'] = {'r': None, 'p': None}

    if len(caffeine_data) >= 5:
        r, p = safe_pearsonr(caffeine_data, stress_data[:len(caffeine_data)])
        correlations['caffeine_vs_stress'] = {'r': round(r, 3) if r else None, 'p': round(p, 3) if p else None}
    else:
        correlations['caffeine_vs_stress'] = {'r': None, 'p': None}

    if len(activity_data) >= 5:
        r, p = safe_pearsonr(activity_data, stress_data[:len(activity_data)])
        correlations['activity_vs_stress'] = {'r': round(r, 3) if r else None, 'p': round(p, 3) if p else None}
    else:
        correlations['activity_vs_stress'] = {'r': None, 'p': None}

    if len(screen_time_data) >= 5:
        r, p = safe_pearsonr(screen_time_data, stress_data[:len(screen_time_data)])
        correlations['screen_time_vs_stress'] = {'r': round(r, 3) if r else None, 'p': round(p, 3) if p else None}
    else:
        correlations['screen_time_vs_stress'] = {'r': None, 'p': None}

    insights = []
    sorted_corrs = sorted(
        [(k, v['r']) for k, v in correlations.items() if v['r'] is not None],
        key=lambda x: abs(x[1]),
        reverse=True
    )

    for corr_name, r in sorted_corrs[:3]:
        if r is None:
            continue

        strength = 'weak'
        if abs(r) > 0.5:
            strength = 'strong'
        elif abs(r) > 0.3:
            strength = 'moderate'

        direction = 'positive' if r > 0 else 'negative'

        if corr_name == 'sleep_vs_stress':
            avg_stress_low_sleep = sum(1 for i, s in enumerate(sleep_data) if s < 6 and i < len(stress_data)) / max(1, sum(1 for s in sleep_data if s < 6))
            insights.append({
                'type': corr_name,
                'text': f'Your sleep duration shows a {strength} {direction} correlation with stress (r={r}). {"On days you slept less than 6 hours, your stress tended to be higher." if r > 0 else "Interestingly, less sleep did not necessarily mean higher stress for you."}',
                'r': r
            })
        elif corr_name == 'activity_vs_stress':
            insights.append({
                'type': corr_name,
                'text': f'Physical activity shows a {strength} {direction} correlation with stress (r={r}). {"Your stress tends to be lower on days with more physical activity." if r < 0 else "Your stress levels are somewhat higher on more active days."}',
                'r': r
            })
        elif corr_name == 'caffeine_vs_stress':
            insights.append({
                'type': corr_name,
                'text': f'Caffeine intake shows a {strength} correlation with your stress levels (r={r}). {"Consider reducing caffeine on high-stress days." if r > 0.3 else "Caffeine does not appear to significantly impact your stress."}',
                'r': r
            })
        elif corr_name == 'screen_time_vs_stress':
            insights.append({
                'type': corr_name,
                'text': f'Screen time before bed shows a {strength} {direction} correlation with stress (r={r}). {"Reducing screen time may help lower your stress levels." if r > 0 else "Screen time does not significantly affect your stress."}',
                'r': r
            })

    top_pair = None
    scatter_data = []
    if sorted_corrs:
        top_corr_name = sorted_corrs[0][0]
        top_r = sorted_corrs[0][1]

        if top_corr_name == 'sleep_vs_stress':
            top_pair = {'x_label': 'Sleep Hours', 'y_label': 'Stress Level', 'x_data': sleep_data[:len(stress_data)], 'y_data': stress_data}
        elif top_corr_name == 'activity_vs_stress':
            top_pair = {'x_label': 'Activity Level', 'y_label': 'Stress Level', 'x_data': activity_data[:len(stress_data)], 'y_data': stress_data}
        elif top_corr_name == 'caffeine_vs_stress':
            top_pair = {'x_label': 'Caffeine (cups)', 'y_label': 'Stress Level', 'x_data': caffeine_data[:len(stress_data)], 'y_data': stress_data}
        elif top_corr_name == 'screen_time_vs_stress':
            top_pair = {'x_label': 'Screen Time (hrs)', 'y_label': 'Stress Level', 'x_data': screen_time_data[:len(stress_data)], 'y_data': stress_data}

    return jsonify({
        'status': 'success',
        'available': True,
        'entry_count': len(entries),
        'correlations': correlations,
        'insights': insights,
        'top_correlation': {
            'pair': top_pair['x_label'].lower().replace(' ', '_') + '_vs_stress' if top_pair else None,
            'r': sorted_corrs[0][1] if sorted_corrs else None,
            'x_label': top_pair['x_label'] if top_pair else None,
            'y_label': top_pair['y_label'] if top_pair else None,
            'scatter_data': [{'x': top_pair['x_data'][i], 'y': top_pair['y_data'][i]} for i in range(min(len(top_pair['x_data']), len(top_pair['y_data'])))] if top_pair else []
        } if top_pair else None
    })


@app.route('/api/weekly-report', methods=['GET'])
@login_required
@limiter.limit("60 per minute")
def api_weekly_report():
    """Generate weekly insight report based on historical data."""
    from datetime import datetime, timedelta

    data_path = os.path.join(os.path.dirname(__file__), 'data', 'raw', 'daily-mood-tracker.csv')

    try:
        df = pd.read_csv(data_path)
    except Exception as e:
        return jsonify({'error': f'Could not load data: {str(e)}', 'status': 'error'}), 500

    if df.empty:
        return jsonify({'error': 'No data available', 'status': 'error'}), 404

    df['parsed_date'] = pd.to_datetime(df['full_date'], format='%d/%m/%Y', errors='coerce')
    df = df.dropna(subset=['parsed_date'])
    df = df.sort_values('parsed_date', ascending=False)

    today = datetime.now()
    start_of_this_week = today - timedelta(days=today.weekday())
    start_of_last_week = start_of_this_week - timedelta(days=7)

    this_week_df = df[(df['parsed_date'] >= start_of_this_week) & (df['parsed_date'] < start_of_this_week + timedelta(days=7))]
    last_week_df = df[(df['parsed_date'] >= start_of_last_week) & (df['parsed_date'] < start_of_this_week)]

    def derive_stress_score(row):
        mood = str(row.get('mood', '')).lower().strip()
        activities = str(row.get('activities', '')).lower()

        base_score = 15

        high_stress_moods = ['angry', 'anxious', 'stressed', 'worried', 'sad', 'depressed', 'overwhelmed']
        low_stress_moods = ['blessed', 'happy', 'excited', 'grateful', 'peaceful', 'relaxed', 'chill', 'focused']

        for m in high_stress_moods:
            if m in mood:
                base_score += 8
        for m in low_stress_moods:
            if m in mood:
                base_score -= 5

        if 'meditation' in activities:
            base_score -= 3
        if 'prayer' in activities:
            base_score -= 2
        if 'exercise' in activities or 'walk' in activities or 'yoga' in activities:
            base_score -= 2
        if 'streaming' in activities or 'youtube' in activities:
            base_score += 2
        if 'power nap' in activities:
            base_score -= 2

        return max(0, min(40, base_score))

    def derive_sleep_hours(row):
        activities = str(row.get('activities', '')).lower()
        if 'power nap' in activities:
            return 1
        if '8' in activities or 'full sleep' in activities:
            return 8
        return 6

    def get_habit_completion(row):
        activities = str(row.get('activities', '')).lower()
        habits = {
            'meditation': 'meditation' in activities,
            'gratitude': 'gratitude' in activities or 'write dairy' in activities,
            'exercise': 'exercise' in activities or 'walk' in activities or 'yoga' in activities,
            'noscreen': 'streaming' not in activities and 'youtube' not in activities,
            'water': True
        }
        return habits

    this_week_df = this_week_df.copy()
    last_week_df = last_week_df.copy()

    this_week_df['stress_score'] = this_week_df.apply(derive_stress_score, axis=1)
    last_week_df['stress_score'] = last_week_df.apply(derive_stress_score, axis=1)

    this_week_df['sleep_hours'] = this_week_df.apply(derive_sleep_hours, axis=1)

    avg_stress_this = this_week_df['stress_score'].mean() if not this_week_df.empty else 0
    avg_stress_last = last_week_df['stress_score'].mean() if not last_week_df.empty else 0

    stress_change = avg_stress_this - avg_stress_last
    stress_direction = 'up' if stress_change > 0 else 'down' if stress_change < 0 else 'same'

    daily_stress = {}
    for _, row in this_week_df.iterrows():
        day_name = row['parsed_date'].strftime('%A')
        daily_stress[day_name] = row['stress_score']

    best_day = min(daily_stress, key=daily_stress.get) if daily_stress else None
    worst_day = max(daily_stress, key=daily_stress.get) if daily_stress else None

    sleep_trend = {}
    for _, row in this_week_df.iterrows():
        day_name = row['parsed_date'].strftime('%A')
        sleep_trend[day_name] = row['sleep_hours']

    mood_counts = this_week_df['mood'].str.strip().str.lower().value_counts()
    most_common_mood = mood_counts.index[0] if not mood_counts.empty else 'unknown'

    habit_completions = {'meditation': 0, 'gratitude': 0, 'exercise': 0, 'noscreen': 0, 'water': 0}
    total_days = len(this_week_df) if not this_week_df.empty else 1

    for _, row in this_week_df.iterrows():
        habits = get_habit_completion(row)
        for h, completed in habits.items():
            if completed:
                habit_completions[h] += 1

    habit_rates = {h: (count / total_days * 100) for h, count in habit_completions.items()}
    overall_habit_rate = sum(habit_rates.values()) / len(habit_rates)

    recommendations = []

    low_sleep_days = [d for d, s in sleep_trend.items() if s < 6]
    if low_sleep_days:
        recommendations.append(f"Your stress was highest on days you slept less than 6 hours. Prioritize sleep on {', '.join(low_sleep_days[:3])}.")

    meditation_count = habit_completions.get('meditation', 0)
    if meditation_count >= 4:
        recommendations.append(f"You completed breathing exercises {meditation_count}/{total_days} days. Great consistency! Keep it up.")
    elif meditation_count < 2 and total_days > 3:
        recommendations.append(f"You completed meditation only {meditation_count}/{total_days} days. Try to add mindfulness - even 5 minutes helps reduce stress.")

    exercise_count = habit_completions.get('exercise', 0)
    if exercise_count >= 4:
        recommendations.append(f"You stayed active {exercise_count}/{total_days} days. Physical activity is helping keep your stress low!")
    elif exercise_count < 3 and total_days > 3:
        recommendations.append("Your activity level was low this week. Try adding a 10-minute walk or yoga session to improve your mood.")

    if best_day and worst_day:
        recommendations.append(f"Your best day was {best_day} (lowest stress) vs {worst_day} (highest stress). Consider what made {best_day} different.")

    if most_common_mood in ['angry', 'anxious', 'stressed', 'worried', 'sad']:
        recommendations.append(f"Your most common mood was '{most_common_mood}'. Consider adding more relaxing activities like meditation or breathing exercises.")
    elif most_common_mood in ['blessed', 'happy', 'excited', 'focused']:
        recommendations.append(f"You had mostly positive moods ({most_common_mood}) this week. Keep doing what's working!")

    if len(recommendations) > 3:
        recommendations = recommendations[:3]
    while len(recommendations) < 3:
        recommendations.append("Stay consistent with your daily habits - small improvements lead to big changes over time.")

    return jsonify({
        'status': 'success',
        'this_week': {
            'avg_stress': round(avg_stress_this, 1),
            'avg_stress_last': round(avg_stress_last, 1),
            'stress_change': round(stress_change, 1),
            'stress_direction': stress_direction,
            'best_day': best_day,
            'worst_day': worst_day,
            'daily_stress': daily_stress,
            'sleep_trend': sleep_trend,
            'most_common_mood': most_common_mood,
            'habit_completion_rate': round(overall_habit_rate, 1),
            'habit_rates': {k: round(v, 1) for k, v in habit_rates.items()},
            'total_days': total_days
        },
        'recommendations': recommendations
    })


@app.route('/cbt')
@login_required
def cbt_page():
    """CBT Thought Reframing Tool page."""
    return render_template('cbt.html')


@app.route('/cbt/save', methods=['POST'])
@login_required
def cbt_save():
    """Save a completed CBT record."""
    data = request.get_json()
    if not data:
        return jsonify({'status': 'error', 'error': 'No data provided'}), 400

    negative_thought = sanitize_text(data.get('negative_thought', ''))
    thought_type = data.get('thought_type', 'not_sure')
    counter_evidence = sanitize_text(data.get('counter_evidence', ''))
    compassionate_reframe = sanitize_text(data.get('compassionate_reframe', ''))
    final_affirmation = sanitize_text(data.get('final_affirmation', ''))
    is_saved = data.get('is_saved_affirmation', False)

    if not negative_thought:
        return jsonify({'status': 'error', 'error': 'Negative thought is required'}), 400

    record_id = db_manager.save_cbt_record(
        user_id=current_user.id,
        negative_thought=negative_thought,
        thought_type=thought_type,
        counter_evidence=counter_evidence,
        compassionate_reframe=compassionate_reframe,
        final_affirmation=final_affirmation,
        is_saved_affirmation=is_saved
    )

    return jsonify({'status': 'success', 'id': record_id})


@app.route('/affirmations')
@login_required
def affirmations_page():
    """Affirmations list page."""
    return render_template('affirmations.html')


@app.route('/api/affirmations', methods=['GET'])
@login_required
def get_affirmations():
    """Get all saved affirmations."""
    records = db_manager.get_cbt_records(user_id=current_user.id, saved_only=True)
    affirmations = [{
        'id': r['id'],
        'negative_thought': r['negative_thought'],
        'thought_type': r['thought_type'],
        'counter_evidence': r['counter_evidence'],
        'compassionate_reframe': r['compassionate_reframe'],
        'final_affirmation': r['final_affirmation'],
        'is_saved_affirmation': bool(r['is_saved_affirmation']),
        'created_at': r['created_at']
    } for r in records]
    return jsonify({'status': 'success', 'affirmations': affirmations})


@app.route('/affirmations/toggle-star', methods=['POST'])
@login_required
def toggle_affirmation_star():
    """Toggle star status of an affirmation."""
    data = request.get_json()
    if not data or 'id' not in data:
        return jsonify({'status': 'error', 'error': 'Record ID required'}), 400

    record_id = data.get('id')
    success = db_manager.toggle_cbt_affirmation_star(user_id=current_user.id, record_id=record_id)

    if success:
        return jsonify({'status': 'success'})
    else:
        return jsonify({'status': 'error', 'error': 'Record not found'}), 404


@app.route('/affirmations/<int:record_id>', methods=['DELETE'])
@login_required
def delete_affirmation(record_id):
    """Delete an affirmation."""
    success = db_manager.delete_cbt_record(user_id=current_user.id, record_id=record_id)
    if success:
        return jsonify({'status': 'success'})
    else:
        return jsonify({'status': 'error', 'error': 'Record not found or cannot be deleted'}), 404


# ---------------- Fitness: body scans, food diary, workouts ----------------

# field -> (type, required, min, max); text fields are capped at 200 chars
FITNESS_FIELDS = {
    'body': {
        'date': (str, True, None, None), 'weight_kg': (float, True, 20, 300),
        'fat_mass_kg': (float, False, 0, 200), 'muscle_mass_kg': (float, False, 0, 200),
        'visceral_fat': (float, False, 0, 60), 'water_kg': (float, False, 0, 200),
        'bone_kg': (float, False, 0, 20), 'bmr_kcal': (float, False, 500, 5000),
        'metabolic_age': (int, False, 5, 120), 'protein_pct': (float, False, 0, 100),
        'notes': (str, False, None, None),
    },
    'food': {
        'date': (str, True, None, None), 'meal': (str, True, None, None), 'item': (str, True, None, None),
        'portion': (str, False, None, None), 'calories': (float, False, 0, 5000),
        'protein_g': (float, False, 0, 500),
    },
    'workout': {
        'date': (str, True, None, None), 'exercise': (str, True, None, None),
        'sets': (int, False, 0, 100), 'reps': (int, False, 0, 1000), 'weight_kg': (float, False, 0, 1000),
        'duration_min': (float, False, 0, 1440), 'notes': (str, False, None, None),
    },
}


def parse_fitness_payload(kind, data):
    """Validate a fitness record. Returns (clean_dict, error_message)."""
    clean = {}
    for field, (typ, required, lo, hi) in FITNESS_FIELDS[kind].items():
        raw = data.get(field)
        if raw is None or (isinstance(raw, str) and raw.strip() == ''):
            if required:
                return None, f'{field} wajib diisi'
            clean[field] = None
            continue
        if typ is str:
            value = str(raw).strip()[:200]
            if field == 'date':
                try:
                    date.fromisoformat(value)
                except ValueError:
                    return None, 'Format tanggal harus YYYY-MM-DD'
        else:
            try:
                value = typ(float(raw)) if typ is int else typ(raw)
            except (TypeError, ValueError):
                return None, f'{field} harus berupa angka'
            if not (lo <= value <= hi):
                return None, f'{field} harus antara {lo} dan {hi}'
        clean[field] = value
    return clean, None


@app.route('/fitness')
@login_required
def fitness_page():
    """Body composition, food diary and workout tracker."""
    return render_template('fitness.html', food_presets=FOOD_PRESETS)


@app.route('/api/fitness', methods=['GET'])
@login_required
@limiter.limit("120 per minute")
def fitness_data():
    """All fitness data for the dashboard (body scans: all; food/workouts: last 90 days)."""
    since = (date.today() - timedelta(days=90)).isoformat()
    return jsonify({
        'status': 'success',
        'goal': db_manager.get_fitness_goal(current_user.id),
        'body': db_manager.get_fitness_records('body', current_user.id),
        'food': db_manager.get_fitness_records('food', current_user.id, since=since),
        'workout': db_manager.get_fitness_records('workout', current_user.id, since=since),
    })


@app.route('/api/fitness/<kind>', methods=['POST'])
@login_required
@limiter.limit("120 per minute")
def add_fitness(kind):
    if kind not in FITNESS_FIELDS:
        return jsonify({'status': 'error', 'error': 'Unknown record type'}), 404
    clean, err = parse_fitness_payload(kind, request.get_json(silent=True) or {})
    if err:
        return jsonify({'status': 'error', 'error': err}), 400
    record_id = db_manager.add_fitness_record(kind, current_user.id, clean)
    return jsonify({'status': 'success', 'id': record_id})


@app.route('/api/fitness/<kind>/<int:record_id>', methods=['DELETE'])
@login_required
@limiter.limit("120 per minute")
def delete_fitness(kind, record_id):
    if kind not in FITNESS_FIELDS:
        return jsonify({'status': 'error', 'error': 'Unknown record type'}), 404
    if db_manager.delete_fitness_record(kind, current_user.id, record_id):
        return jsonify({'status': 'success'})
    return jsonify({'status': 'error', 'error': 'Record not found'}), 404


@app.route('/api/fitness/goal', methods=['POST'])
@login_required
@limiter.limit("30 per minute")
def save_fitness_goal():
    data = request.get_json(silent=True) or {}
    try:
        target = float(data.get('target_weight_kg'))
        calories = float(data['calorie_target']) if data.get('calorie_target') not in (None, '') else None
        protein = float(data['protein_target_g']) if data.get('protein_target_g') not in (None, '') else None
    except (TypeError, ValueError):
        return jsonify({'status': 'error', 'error': 'Target harus berupa angka'}), 400
    if not 30 <= target <= 250:
        return jsonify({'status': 'error', 'error': 'Target berat harus antara 30 dan 250 kg'}), 400
    db_manager.save_fitness_goal(current_user.id, target, calories, protein)
    return jsonify({'status': 'success'})


# ---------------- Life Wheel: daily 1-10 score for 7 life areas ----------------

LIFE_AREA_KEYS = {a['key'] for a in LIFE_AREAS}


@app.route('/life-wheel')
@login_required
def life_wheel_page():
    """Daily scoring of the 7 life areas, shown as a wheel, bars and trend."""
    return render_template('life_wheel.html', life_areas=LIFE_AREAS)


@app.route('/api/life-wheel', methods=['GET'])
@login_required
@limiter.limit("120 per minute")
def life_wheel_data():
    """Scores for the last 90 days."""
    since = (date.today() - timedelta(days=90)).isoformat()
    return jsonify({'status': 'success', 'scores': db_manager.get_life_scores(current_user.id, since=since)})


@app.route('/api/life-wheel', methods=['POST'])
@login_required
@limiter.limit("60 per minute")
def save_life_wheel():
    """Save one day's scores: {"date": "YYYY-MM-DD", "scores": {area: {"score": 1-10, "note": "..."}}}."""
    data = request.get_json(silent=True) or {}
    try:
        day = date.fromisoformat(str(data.get('date', ''))).isoformat()
    except ValueError:
        return jsonify({'status': 'error', 'error': 'Tanggal tidak valid'}), 400
    if day > date.today().isoformat():
        return jsonify({'status': 'error', 'error': 'Tanggal tidak boleh di masa depan'}), 400
    raw = data.get('scores')
    if not isinstance(raw, dict) or not raw:
        return jsonify({'status': 'error', 'error': 'Isi minimal satu skor'}), 400
    items = []
    for area, val in raw.items():
        if area not in LIFE_AREA_KEYS or not isinstance(val, dict):
            return jsonify({'status': 'error', 'error': f'Elemen tidak dikenal: {area}'}), 400
        score = val.get('score')
        if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 10:
            return jsonify({'status': 'error', 'error': 'Skor harus angka bulat 1 sampai 10'}), 400
        note = val.get('note')
        note = str(note).strip()[:200] if note not in (None, '') else None
        items.append({'area': area, 'score': score, 'note': note or None})
    db_manager.save_life_scores(current_user.id, day, items)
    return jsonify({'status': 'success'})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
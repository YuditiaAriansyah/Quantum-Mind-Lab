"""
Quantum Mind - Flask Web Application
Stress Level Prediction using Machine Learning with Real-time Analytics
"""

import os
import sys
import json
import re
import numpy as np
import pandas as pd
from datetime import datetime, date
from flask import Flask, render_template, request, jsonify, Response
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import joblib
import csv
import warnings

warnings.filterwarnings('ignore')

app = Flask(__name__)
app.config['SECRET_KEY'] = 'quantum-mind-secret-key-2026'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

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
    'heart_rate': {'min': 30, 'max': 250, 'type': float},
    'activity_level': {'min': 1, 'max': 5, 'type': float},
    'stress_score': {'min': 0, 'max': 40, 'type': float},
    'resilience_score': {'min': 0, 'max': 100, 'type': float}
}

HABIT_IDS = ['meditation', 'gratitude', 'exercise', 'noscreen', 'water']

classical_model = None
scaler = None
is_model_loaded = False
data_stats = None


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


def save_user_entry(data):
    """Save user entry to JSON file for persistence with duplicate check and XSS sanitization."""
    data_dir = get_data_dir()
    os.makedirs(data_dir, exist_ok=True)

    entry_file = os.path.join(data_dir, 'entries.json')
    entries = []

    if os.path.exists(entry_file):
        try:
            with open(entry_file, 'r') as f:
                entries = json.load(f)
        except (json.JSONDecodeError, IOError):
            entries = []

    today_date = date.today().isoformat()
    existing_index = None
    for i, entry in enumerate(entries):
        entry_date = get_entry_date_from_timestamp(entry.get('timestamp', ''))
        if entry_date == today_date:
            existing_index = i
            break

    entry = {
        'schema_version': CURRENT_SCHEMA_VERSION,
        'date': today_date,
        'timestamp': datetime.now().isoformat(),
        'sleep_hours': float(data.get('sleep_hours', 0)),
        'heart_rate': float(data.get('heart_rate', 0)),
        'activity_level': float(data.get('activity_level', 0)),
        'stress_score': float(data.get('stress_score', 0)),
        'resilience_score': float(data.get('resilience_score', 50)),
        'prediction': data.get('prediction', ''),
        'prediction_code': int(data.get('prediction_code', 0)),
        'confidence': float(data.get('confidence', 0)),
        'risk_level': data.get('risk_level', ''),
        'daily_notes': sanitize_text(data.get('daily_notes', '')),
        'selected_tags': sanitize_text(data.get('selected_tags', '')),
        'daily_intention': sanitize_text(data.get('daily_intention', '')),
        'gratitude_1': sanitize_text(data.get('gratitude_1', '')),
        'gratitude_2': sanitize_text(data.get('gratitude_2', '')),
        'gratitude_3': sanitize_text(data.get('gratitude_3', '')),
        'win_of_day': sanitize_text(data.get('win_of_day', '')),
        'emotional_release': sanitize_text(data.get('emotional_release', '')),
        'lesson_learned': sanitize_text(data.get('lesson_learned', '')),
        'habits': {
            'meditation': bool(data.get('habit_meditation', False)),
            'gratitude': bool(data.get('habit_gratitude', False)),
            'exercise': bool(data.get('habit_exercise', False)),
            'noscreen': bool(data.get('habit_noscreen', False)),
            'water': bool(data.get('habit_water', False))
        }
    }

    if existing_index is not None:
        entry['previous_entries'] = entries[existing_index].get('previous_entries', 0) + 1
        entries[existing_index] = entry
    else:
        entry['previous_entries'] = 0
        entries.append(entry)

    try:
        with open(entry_file, 'w') as f:
            json.dump(entries, f, indent=2)
        return True
    except IOError:
        return False


def train_model_with_real_data():
    """Train model using synthetic data matching the notebook model."""
    global classical_model, scaler, is_model_loaded, data_stats

    models_dir = get_models_dir()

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
            'analysis_summary': f"Based on analysis of {n_samples} samples: {str(round(stressed_count/n_samples*100, 1))}% show signs of elevated stress, while {str(round(normal_count/n_samples*100, 1))}% indicate normal stress levels."
        }

        os.makedirs(models_dir, exist_ok=True)
        joblib.dump(classical_model, os.path.join(models_dir, 'stress_model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'scaler.pkl'))
        joblib.dump(data_stats, os.path.join(models_dir, 'data_stats.pkl'))

        print(f"Model trained with {n_samples} samples")
        print(f"Features: sleep_hours, resting_heart_rate, physical_activity, stress_score")
        print(f"Class distribution: Normal={normal_count}, Stressed={stressed_count}")

    except Exception as e:
        print(f"Error training model with real data: {e}")
        import traceback
        traceback.print_exc()
        train_default_model()


def train_default_model():
    """Train a default model for demonstration."""
    global classical_model, scaler, is_model_loaded, data_stats

    models_dir = get_models_dir()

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

        stressed_count = int(sum(stress_level))
        normal_count = n_samples - stressed_count

        data_stats = {
            'mood_samples': 0,
            'stress_samples': n_samples,
            'top_moods': [],
            'top_activities': [],
            'stress_distribution': {'0': normal_count, '1': stressed_count},
            'mood_distribution': {},
            'analysis_summary': 'Synthetic data model for demonstration purposes.'
        }

        os.makedirs(models_dir, exist_ok=True)
        joblib.dump(classical_model, os.path.join(models_dir, 'stress_model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'scaler.pkl'))
        joblib.dump(data_stats, os.path.join(models_dir, 'data_stats.pkl'))

        print("Default model trained and saved")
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
    global classical_model, scaler, is_model_loaded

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

        label = "Normal" if prediction == 0 else "Stressed"
        risk_level = calculate_risk_level(stress_score, sleep_hours)
        stress_category = get_stress_category(stress_score)

        return {
            'prediction': label,
            'prediction_code': int(prediction),
            'confidence': round(confidence * 100, 1),
            'risk_level': risk_level,
            'stress_category': stress_category['category'],
            'stress_category_level': stress_category['level'],
            'stress_description': stress_category['description'],
            'features': {
                'sleep_hours': sleep_hours,
                'heart_rate': heart_rate,
                'activity_level': activity_level,
                'stress_score': stress_score
            },
            'status': 'success'
        }
    except Exception as e:
        return {
            'error': str(e),
            'status': 'error'
        }


print("Initializing Quantum Mind application...")
print("Training model...")
train_model_with_real_data()
print("Model ready.")


@app.route('/')
def index():
    """Main page."""
    return render_template('index.html')


@app.route('/about')
def about():
    """About page."""
    return render_template('about.html')


@app.route('/weekly-report')
def weekly_report():
    """Weekly Insight Report page."""
    return render_template('weekly-report.html')


@app.route('/api/predict', methods=['POST'])
def api_predict():
    """API endpoint for stress prediction."""
    data = request.get_json()

    required_fields = ['sleep_hours', 'heart_rate', 'activity_level', 'stress_score']

    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing field: {field}', 'status': 'error'}), 400

    for field, value in data.items():
        if field in VALIDATION_RULES:
            if not validate_input(value, field):
                return jsonify({
                    'error': f'Invalid {field}: must be between {VALIDATION_RULES[field]["min"]} and {VALIDATION_RULES[field]["max"]}',
                    'status': 'error'
                }), 400

    try:
        result = predict_stress(
            sleep_hours=float(data['sleep_hours']),
            heart_rate=float(data['heart_rate']),
            activity_level=float(data['activity_level']),
            stress_score=float(data['stress_score'])
        )

        if result['status'] == 'success':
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

            save_user_entry(result)

            return jsonify(result)
        else:
            return jsonify(result), 500

    except ValueError as e:
        return jsonify({'error': 'Invalid input values', 'status': 'error'}), 400
    except Exception as e:
        return jsonify({'error': 'Server error', 'status': 'error'}), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'model_loaded': is_model_loaded,
        'model_type': 'RandomForest' if is_model_loaded else None
    })


@app.route('/api/model-info', methods=['GET'])
def model_info():
    """Get model information."""
    return jsonify({
        'name': 'Quantum Mind - Stress Prediction',
        'version': '1.0',
        'type': 'Machine Learning Classification (PoC)',
        'model_type': 'RandomForest Classifier' if is_model_loaded else 'Not Loaded',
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


@app.route('/api/data-stats', methods=['GET'])
def get_data_stats():
    """Get data statistics and analysis results."""
    global data_stats
    return jsonify(data_stats if data_stats else {})


@app.route('/api/user-entries', methods=['GET'])
def get_user_entries():
    """Get user entries for analytics."""
    data_dir = get_data_dir()
    entries_file = os.path.join(data_dir, 'entries.json')

    if not os.path.exists(entries_file):
        return jsonify({'entries': [], 'status': 'success'})

    try:
        with open(entries_file, 'r') as f:
            entries = json.load(f)

        user_entries = []
        for entry in entries:
            user_entry = {
                'date': entry.get('date', ''),
                'sleep_hours': entry.get('sleep_hours', 0),
                'heart_rate': entry.get('heart_rate', 0),
                'activity_level': entry.get('activity_level', 0),
                'stress_score': entry.get('stress_score', 0),
                'resilience_score': entry.get('resilience_score', 0),
                'prediction': entry.get('prediction', ''),
                'risk_level': entry.get('risk_level', ''),
                'daily_notes': entry.get('daily_notes', ''),
                'selected_tags': entry.get('selected_tags', ''),
                'daily_intention': entry.get('daily_intention', ''),
                'gratitude_1': entry.get('gratitude_1', ''),
                'gratitude_2': entry.get('gratitude_2', ''),
                'gratitude_3': entry.get('gratitude_3', ''),
                'win_of_day': entry.get('win_of_day', ''),
                'emotional_release': entry.get('emotional_release', ''),
                'lesson_learned': entry.get('lesson_learned', ''),
                'habits': entry.get('habits', {}),
            }
            user_entries.append(user_entry)

        return jsonify({'entries': user_entries, 'status': 'success'})
    except (json.JSONDecodeError, IOError):
        return jsonify({'entries': [], 'status': 'success'})


@app.route('/api/export/json', methods=['GET'])
def export_entries_json():
    """Export all user entries as JSON file."""
    data_dir = get_data_dir()
    entries_file = os.path.join(data_dir, 'entries.json')

    if not os.path.exists(entries_file):
        return jsonify({'error': 'No entries found', 'status': 'error'}), 404

    try:
        with open(entries_file, 'r') as f:
            entries = json.load(f)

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
    except (json.JSONDecodeError, IOError) as e:
        return jsonify({'error': f'Export failed: {str(e)}', 'status': 'error'}), 500


@app.route('/api/export/csv', methods=['GET'])
def export_entries_csv():
    """Export all user entries as CSV file."""
    data_dir = get_data_dir()
    entries_file = os.path.join(data_dir, 'entries.json')

    if not os.path.exists(entries_file):
        return jsonify({'error': 'No entries found', 'status': 'error'}), 404

    try:
        with open(entries_file, 'r') as f:
            entries = json.load(f)

        if not entries:
            return jsonify({'error': 'No entries to export', 'status': 'error'}), 404

        fieldnames = [
            'date', 'timestamp', 'sleep_hours', 'heart_rate', 'activity_level',
            'stress_score', 'resilience_score', 'prediction', 'prediction_code',
            'confidence', 'risk_level', 'daily_notes', 'selected_tags',
            'daily_intention', 'gratitude_1', 'gratitude_2', 'gratitude_3',
            'win_of_day', 'emotional_release', 'lesson_learned',
            'habit_meditation', 'habit_gratitude', 'habit_exercise',
            'habit_noscreen', 'habit_water', 'previous_entries'
        ]

        def generate():
            import io
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            for entry in entries:
                row = dict(entry)
                if 'habits' in entry:
                    for habit_id in HABIT_IDS:
                        row[f'habit_{habit_id}'] = entry['habits'].get(habit_id, False)
                writer.writerow(row)
            return output.getvalue()

        response = Response(
            generate(),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename=quantum-mind-export-{date.today().isoformat()}.csv'}
        )
        return response
    except (json.JSONDecodeError, IOError) as e:
        return jsonify({'error': f'Export failed: {str(e)}', 'status': 'error'}), 500


@app.route('/api/weekly-report', methods=['GET'])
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


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
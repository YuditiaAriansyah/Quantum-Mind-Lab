"""
Quantum Mind - SQLite Database Manager
Provides persistent storage with concurrent write safety and query capabilities.
"""

import os
import json
import sqlite3
import shutil
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

from dotenv import load_dotenv

load_dotenv()


class User(UserMixin):
    def __init__(self, id: int, username: str, email: str, password_hash: str = None, created_at: str = None, last_login: str = None, onboarding_completed: int = 0):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.created_at = created_at or datetime.now().isoformat()
        self.last_login = last_login
        self.onboarding_completed = onboarding_completed

    @staticmethod
    def get_by_username(db_manager, username: str) -> Optional['User']:
        conn = db_manager._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return User(row['id'], row['username'], row['email'], row['password_hash'], row['created_at'], row['last_login'], row['onboarding_completed'] if 'onboarding_completed' in row.keys() else 0)
        return None

    @staticmethod
    def get_by_email(db_manager, email: str) -> Optional['User']:
        conn = db_manager._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return User(row['id'], row['username'], row['email'], row['password_hash'], row['created_at'], row['last_login'], row['onboarding_completed'] if 'onboarding_completed' in row.keys() else 0)
        return None

    @staticmethod
    def get_by_id(db_manager, user_id: int) -> Optional['User']:
        conn = db_manager._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return User(row['id'], row['username'], row['email'], row['password_hash'], row['created_at'], row['last_login'], row['onboarding_completed'] if 'onboarding_completed' in row.keys() else 0)
        return None

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def update_last_login(self, db_manager) -> None:
        conn = db_manager._get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET last_login = ? WHERE id = ?', (datetime.now().isoformat(), self.id))
        conn.commit()
        conn.close()

    def complete_onboarding(self, db_manager) -> None:
        conn = db_manager._get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET onboarding_completed = 1 WHERE id = ?', (self.id,))
        conn.commit()
        conn.close()
        self.onboarding_completed = 1

    def needs_onboarding(self) -> bool:
        return self.onboarding_completed == 0


class DatabaseManager:
    ENTRIES_JSON_PATH = os.path.join(os.path.dirname(__file__), 'data', 'user_entries', 'entries.json')
    BACKUP_DIR = os.path.join(os.path.dirname(__file__), 'data', 'backups')

    def __init__(self):
        database_url = os.environ.get('DATABASE_URL', '')

        if database_url.startswith('postgresql'):
            self.db_path = None
            self.use_sqlite = False
        elif database_url.startswith('sqlite'):
            self.db_path = database_url.replace('sqlite:///', '')
            self.use_sqlite = True
        else:
            self.db_path = os.path.join(os.path.dirname(__file__), 'data', 'quantum_mind.db')
            self.use_sqlite = True

        self.entries_json_path = self.ENTRIES_JSON_PATH
        self.backup_dir = self.BACKUP_DIR
        self._ensure_dirs()
        self.init_db()
        self._migrate_if_needed()
        self._start_auto_backup_scheduler()

    def _ensure_dirs(self):
        if self.use_sqlite and self.db_path:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(self.backup_dir, exist_ok=True)

    def _get_connection(self) -> sqlite3.Connection:
        if self.use_sqlite:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            return conn
        else:
            raise NotImplementedError("PostgreSQL support not yet implemented")

    def init_db(self) -> None:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT,
                last_login TEXT,
                onboarding_completed INTEGER DEFAULT 0
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                sleep_hours REAL,
                work_hours REAL,
                physical_activity INTEGER,
                caffeine_intake INTEGER,
                screen_time REAL,
                social_interactions INTEGER,
                age INTEGER,
                gender TEXT,
                stress_prediction INTEGER,
                stress_category TEXT,
                confidence_score REAL,
                model_used TEXT,
                created_at TEXT NOT NULL,
                raw_data TEXT,
                heart_rate REAL,
                daily_intention TEXT,
                gratitude_1 TEXT,
                gratitude_2 TEXT,
                gratitude_3 TEXT,
                morning_energy INTEGER,
                win_of_day TEXT,
                lesson_learned TEXT,
                emotional_release TEXT,
                mood_tags TEXT,
                checkin_morning_at TEXT,
                checkin_evening_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_daily_entries_date ON daily_entries(date)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_daily_entries_user_id ON daily_entries(user_id)
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS habit_completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                habit_key TEXT NOT NULL,
                completed_date TEXT NOT NULL,
                completed_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        cursor.execute('''
            CREATE UNIQUE INDEX IF NOT EXISTS idx_habit_completions_unique ON habit_completions(user_id, habit_key, completed_date)
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cbt_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                negative_thought TEXT,
                thought_type TEXT,
                counter_evidence TEXT,
                compassionate_reframe TEXT,
                final_affirmation TEXT,
                is_saved_affirmation INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_cbt_records_user_id ON cbt_records(user_id)
        ''')
        # Fitness: body scans, food diary, workouts, per-user goal
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS body_measurements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                weight_kg REAL NOT NULL,
                fat_mass_kg REAL,
                muscle_mass_kg REAL,
                visceral_fat REAL,
                water_kg REAL,
                bone_kg REAL,
                bmr_kcal REAL,
                metabolic_age INTEGER,
                protein_pct REAL,
                notes TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS food_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                meal TEXT NOT NULL,
                item TEXT NOT NULL,
                portion TEXT,
                calories REAL DEFAULT 0,
                protein_g REAL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS workout_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                exercise TEXT NOT NULL,
                sets INTEGER,
                reps INTEGER,
                weight_kg REAL,
                duration_min REAL,
                notes TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fitness_goals (
                user_id INTEGER PRIMARY KEY,
                target_weight_kg REAL NOT NULL,
                calorie_target REAL,
                protein_target_g REAL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS life_wheel_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                area TEXT NOT NULL,
                score INTEGER NOT NULL,
                note TEXT,
                updated_at TEXT NOT NULL,
                UNIQUE (user_id, date, area),
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        for table in ('body_measurements', 'food_logs', 'workout_logs'):
            cursor.execute(f'CREATE INDEX IF NOT EXISTS idx_{table}_user_date ON {table}(user_id, date)')
        conn.commit()
        conn.close()

    def create_user(self, username: str, email: str, password: str) -> User:
        conn = self._get_connection()
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        temp_user = User(None, username, email)
        temp_user.set_password(password)
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, created_at)
            VALUES (?, ?, ?, ?)
        ''', (username, email, temp_user.password_hash, timestamp))
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return User(user_id, username, email, temp_user.password_hash, timestamp)

    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        user = User.get_by_username(self, username)
        if user and user.check_password(password):
            user.update_last_login(self)
            return user
        return None

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        return User.get_by_id(self, user_id)

    def _migrate_if_needed(self) -> None:
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT onboarding_completed FROM users LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE users ADD COLUMN onboarding_completed INTEGER DEFAULT 0")

        if not os.path.exists(self.entries_json_path):
            conn.close()
            return

        cursor.execute('SELECT COUNT(*) FROM daily_entries')
        count = cursor.fetchone()[0]

        if count > 0:
            conn.close()
            return

        try:
            with open(self.entries_json_path, 'r') as f:
                entries = json.load(f)

            for entry in entries:
                self._insert_entry_from_json(conn, entry)

            conn.commit()
            conn.close()

            backup_path = self.entries_json_path + '.bak'
            if os.path.exists(backup_path):
                os.remove(backup_path)
            shutil.move(self.entries_json_path, backup_path)
            print(f"Migration complete: {len(entries)} entries migrated to SQLite. Backup created at {backup_path}")
        except (json.JSONDecodeError, IOError, sqlite3.Error) as e:
            conn.close()
            print(f"Migration skipped or failed: {e}")

    def _insert_entry_from_json(self, conn: sqlite3.Connection, entry: Dict[str, Any]) -> None:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO daily_entries (
                user_id, date, timestamp, sleep_hours, work_hours, physical_activity,
                caffeine_intake, screen_time, social_interactions, age, gender,
                stress_prediction, stress_category, confidence_score, model_used, created_at, raw_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            'default',
            entry.get('date', ''),
            entry.get('timestamp', ''),
            entry.get('sleep_hours'),
            entry.get('work_hours'),
            entry.get('activity_level'),
            entry.get('caffeine_intake', 0),
            entry.get('screen_time', 0.0),
            entry.get('social_interactions', 0),
            entry.get('age'),
            entry.get('gender', ''),
            entry.get('prediction_code', 0) if entry.get('prediction') == 'Stressed' else 0,
            entry.get('risk_level', ''),
            entry.get('confidence'),
            entry.get('model_used', 'RandomForest'),
            entry.get('timestamp', datetime.now().isoformat()),
            json.dumps(entry)
        ))

    def save_entry(self, data: Dict[str, Any], user_id: int = None) -> Dict[str, Any]:
        if user_id is None:
            return {'success': False, 'error': 'User not authenticated'}

        conn = self._get_connection()
        cursor = conn.cursor()

        today_date = date.today().isoformat()
        cursor.execute('SELECT id FROM daily_entries WHERE date = ? AND user_id = ?', (today_date, user_id))
        existing = cursor.fetchone()

        is_update = existing is not None
        entry_id = existing['id'] if existing else None

        sleep_hours = float(data.get('sleep_hours') or data.get('features', {}).get('sleep_hours', 0) or 0)
        heart_rate = float(data.get('heart_rate') or data.get('features', {}).get('heart_rate', 0) or 0)
        activity_level = int(float(data.get('activity_level') or data.get('features', {}).get('activity_level', 0) or 0))
        stress_score = float(data.get('stress_score') or data.get('features', {}).get('stress_score', 0) or 0)

        timestamp = datetime.now().isoformat()

        prediction = data.get('prediction', '')
        prediction_code = 1 if prediction == 'Stressed' else 0
        stress_category = data.get('risk_level', '')
        confidence_score = float(data.get('confidence', 0))
        model_used = data.get('model_used', 'RandomForest_v1')

        if is_update:
            cursor.execute('''
                UPDATE daily_entries SET
                    timestamp = ?, sleep_hours = ?, physical_activity = ?,
                    stress_prediction = ?, stress_category = ?, confidence_score = ?,
                    model_used = ?, raw_data = ?
                WHERE id = ? AND user_id = ?
            ''', (
                timestamp, sleep_hours, activity_level,
                prediction_code, stress_category, confidence_score,
                model_used, json.dumps(data), entry_id, user_id
            ))
        else:
            cursor.execute('''
                INSERT INTO daily_entries (
                    user_id, date, timestamp, sleep_hours, work_hours, physical_activity,
                    caffeine_intake, screen_time, social_interactions, age, gender,
                    stress_prediction, stress_category, confidence_score, model_used, created_at, raw_data
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id, today_date, timestamp, sleep_hours,
                data.get('work_hours', 0), activity_level,
                data.get('caffeine_intake', 0), data.get('screen_time', 0.0),
                data.get('social_interactions', 0), data.get('age'),
                data.get('gender', ''), prediction_code, stress_category,
                confidence_score, model_used, timestamp, json.dumps(data)
            ))

        conn.commit()
        conn.close()

        return {'success': True, 'is_update': is_update, 'id': entry_id}

    def get_all_entries(self, user_id: int = None) -> List[Dict[str, Any]]:
        if user_id is None:
            return []
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM daily_entries WHERE user_id = ? ORDER BY date DESC, timestamp DESC
        ''', (user_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_entries_by_date_range(self, start: str, end: str, user_id: int = None) -> List[Dict[str, Any]]:
        if user_id is None:
            return []
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM daily_entries
            WHERE user_id = ? AND date >= ? AND date <= ?
            ORDER BY date DESC, timestamp DESC
        ''', (user_id, start, end))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_weekly_entries(self, user_id: int = None) -> List[Dict[str, Any]]:
        end_date = date.today().isoformat()
        start_date = (date.today() - timedelta(days=7)).isoformat()
        return self.get_entries_by_date_range(start_date, end_date, user_id)

    def get_entry_count(self, user_id: int = None) -> int:
        if user_id is None:
            return 0
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM daily_entries WHERE user_id = ?', (user_id,))
        count = cursor.fetchone()[0]
        conn.close()
        return count

    def complete_user_onboarding(self, user_id: int) -> None:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET onboarding_completed = 1 WHERE id = ?', (user_id,))
        conn.commit()
        conn.close()

    def backup_to_json(self, filepath: Optional[str] = None) -> str:
        if filepath is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filepath = os.path.join(self.backup_dir, f'entries_backup_{timestamp}.json')

        entries = self.get_all_entries()
        backup_data = {
            'schema_version': '1.1',
            'exported_at': datetime.now().isoformat(),
            'total_entries': len(entries),
            'entries': entries
        }

        with open(filepath, 'w') as f:
            json.dump(backup_data, f, indent=2)

        self._cleanup_old_backups(keep_count=7)

        return filepath

    def _cleanup_old_backups(self, keep_count: int = 7) -> None:
        if not os.path.exists(self.backup_dir):
            return

        backup_files = []
        for f in os.listdir(self.backup_dir):
            if f.startswith('entries_backup_') and f.endswith('.json'):
                backup_files.append(os.path.join(self.backup_dir, f))

        backup_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)

        for old_backup in backup_files[keep_count:]:
            try:
                os.remove(old_backup)
            except OSError:
                pass

    def _start_auto_backup_scheduler(self) -> None:
        last_backup_file = os.path.join(self.backup_dir, '.last_backup_date')
        today = date.today().isoformat()

        if os.path.exists(last_backup_file):
            try:
                with open(last_backup_file, 'r') as f:
                    last_backup_date = f.read().strip()
                if last_backup_date == today:
                    return
            except (IOError, ValueError):
                pass

        self.backup_to_json()
        try:
            with open(last_backup_file, 'w') as f:
                f.write(today)
        except IOError:
            pass

    def get_entries_for_api(self, user_id: int = None, limit: Optional[int] = None, offset: int = 0) -> Dict[str, Any]:
        if user_id is None:
            return {'entries': [], 'total_count': 0, 'limit': limit, 'offset': offset}

        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM daily_entries WHERE user_id = ?', (user_id,))
        total_count = cursor.fetchone()[0]

        if limit is not None:
            cursor.execute('''
                SELECT * FROM daily_entries WHERE user_id = ? ORDER BY date DESC, timestamp DESC LIMIT ? OFFSET ?
            ''', (user_id, limit, offset))
        else:
            cursor.execute('''
                SELECT * FROM daily_entries WHERE user_id = ? ORDER BY date DESC, timestamp DESC
            ''', (user_id,))

        rows = cursor.fetchall()
        conn.close()

        entries = []
        for row in rows:
            entry = dict(row)
            if entry.get('raw_data'):
                try:
                    raw = json.loads(entry['raw_data'])
                    entry.update({
                        'id': entry.get('id', ''),
                        'date': entry.get('date', ''),
                        'timestamp': entry.get('timestamp', ''),
                        'sleep_hours': entry.get('sleep_hours', 0),
                        'heart_rate': raw.get('heart_rate', 0),
                        'activity_level': entry.get('physical_activity', 0),
                        'stress_score': raw.get('stress_score', 0),
                        'resilience_score': raw.get('resilience_score', 0),
                        'prediction': 'Stressed' if entry.get('stress_prediction') == 1 else 'Normal',
                        'risk_level': entry.get('stress_category', ''),
                        'stress_analysis_result': entry.get('stress_category', ''),
                        'daily_notes': raw.get('daily_notes', ''),
                        'mood_tags': raw.get('mood_tags', []),
                        'selected_tags': raw.get('selected_tags', ''),
                        'daily_intention': raw.get('daily_intention', ''),
                        'gratitude_1': raw.get('gratitude_1', ''),
                        'gratitude_2': raw.get('gratitude_2', ''),
                        'gratitude_3': raw.get('gratitude_3', ''),
                        'win_of_day': raw.get('win_of_day', ''),
                        'emotional_release': raw.get('emotional_release', ''),
                        'lesson_learned': raw.get('lesson_learned', ''),
                        'journal': raw.get('journal', {}),
                        'habits': raw.get('habits', {}),
                        'cbt_records': raw.get('cbt_records', []),
                    })
                except json.JSONDecodeError:
                    pass
            entries.append(entry)

        return {
            'entries': entries,
            'total_count': total_count,
            'limit': limit,
            'offset': offset
        }

    def get_weekly_report_data(self, user_id: int = None) -> Dict[str, Any]:
        entries = self.get_weekly_entries(user_id)
        if not entries:
            return {
                'entries': [],
                'weekly_stats': {},
                'total_entries': 0
            }

        total_count = len(entries)
        avg_stress = sum(e.get('stress_prediction', 0) for e in entries) / total_count if total_count > 0 else 0
        avg_sleep = sum(e.get('sleep_hours', 0) for e in entries) / total_count if total_count > 0 else 0

        return {
            'entries': entries,
            'weekly_stats': {
                'avg_stress': round(avg_stress, 1),
                'avg_sleep': round(avg_sleep, 1),
                'total_entries': total_count
            },
            'total_entries': total_count
        }

    def toggle_habit(self, user_id: int, habit_key: str, completed_date: str) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id FROM habit_completions
            WHERE user_id = ? AND habit_key = ? AND completed_date = ?
        ''', (user_id, habit_key, completed_date))
        existing = cursor.fetchone()

        if existing:
            cursor.execute('''
                DELETE FROM habit_completions
                WHERE user_id = ? AND habit_key = ? AND completed_date = ?
            ''', (user_id, habit_key, completed_date))
            conn.commit()
            conn.close()
            return False
        else:
            cursor.execute('''
                INSERT INTO habit_completions (user_id, habit_key, completed_date, completed_at)
                VALUES (?, ?, ?, ?)
            ''', (user_id, habit_key, completed_date, datetime.now().isoformat()))
            conn.commit()
            conn.close()
            return True

    def get_habit_completions(self, user_id: int, date: str) -> List[str]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT habit_key FROM habit_completions
            WHERE user_id = ? AND completed_date = ?
        ''', (user_id, date))
        rows = cursor.fetchall()
        conn.close()
        return [row['habit_key'] for row in rows]

    def get_habit_streak(self, user_id: int, habit_key: str) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT completed_date FROM habit_completions
            WHERE user_id = ? AND habit_key = ?
            ORDER BY completed_date DESC
        ''', (user_id, habit_key))
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return 0

        streak = 0
        today = date.today()
        expected_date = today

        for row in rows:
            completed_date = datetime.strptime(row['completed_date'], '%Y-%m-%d').date()

            if streak == 0:
                if completed_date == today:
                    expected_date = today - timedelta(days=1)
                    streak = 1
                elif completed_date == today - timedelta(days=1):
                    expected_date = completed_date - timedelta(days=1)
                    streak = 0
                else:
                    return 0
            else:
                if completed_date == expected_date:
                    streak += 1
                    expected_date = completed_date - timedelta(days=1)
                else:
                    break

        return streak

    def get_habit_weekly_matrix(self, user_id: int) -> Dict[str, List[bool]]:
        conn = self._get_connection()
        cursor = conn.cursor()

        today = date.today()
        week_dates = [(today - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]

        weekly_matrix = {}
        for habit_key in ['breathing', 'gratitude', 'movement', 'no_screen', 'water']:
            weekly_matrix[habit_key] = []

            placeholders = ','.join(['?'] * len(week_dates))
            cursor.execute(f'''
                SELECT completed_date FROM habit_completions
                WHERE user_id = ? AND habit_key = ? AND completed_date IN ({placeholders})
            ''', (user_id, habit_key) + tuple(week_dates))
            completed = set(row['completed_date'] for row in cursor.fetchall())

            for d in week_dates:
                weekly_matrix[habit_key].append(d in completed)

        conn.close()
        return weekly_matrix

    def get_weekly_habit_completion_rate(self, user_id: int) -> float:
        matrix = self.get_habit_weekly_matrix(user_id)
        if not matrix:
            return 0.0

        total_possible = 5 * 7
        total_completed = sum(sum(day) for day in matrix.values())
        return round(total_completed / total_possible * 100, 1) if total_possible > 0 else 0.0

    def save_cbt_record(self, user_id: int, negative_thought: str, thought_type: str,
                       counter_evidence: str, compassionate_reframe: str,
                       final_affirmation: str, is_saved_affirmation: bool = False) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        cursor.execute('''
            INSERT INTO cbt_records (
                user_id, negative_thought, thought_type, counter_evidence,
                compassionate_reframe, final_affirmation, is_saved_affirmation, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, negative_thought, thought_type, counter_evidence,
              compassionate_reframe, final_affirmation, 1 if is_saved_affirmation else 0, timestamp))
        conn.commit()
        record_id = cursor.lastrowid
        conn.close()
        return record_id

    def get_cbt_records(self, user_id: int, saved_only: bool = False) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        if saved_only:
            cursor.execute('''
                SELECT * FROM cbt_records
                WHERE user_id = ? AND is_saved_affirmation = 1
                ORDER BY created_at DESC
            ''', (user_id,))
        else:
            cursor.execute('''
                SELECT * FROM cbt_records WHERE user_id = ? ORDER BY created_at DESC
            ''', (user_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def toggle_cbt_affirmation_star(self, user_id: int, record_id: int) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT is_saved_affirmation FROM cbt_records WHERE id = ? AND user_id = ?
        ''', (record_id, user_id))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return False
        new_value = 0 if row['is_saved_affirmation'] else 1
        cursor.execute('''
            UPDATE cbt_records SET is_saved_affirmation = ? WHERE id = ? AND user_id = ?
        ''', (new_value, record_id, user_id))
        conn.commit()
        conn.close()
        return True

    def delete_cbt_record(self, user_id: int, record_id: int) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            DELETE FROM cbt_records WHERE id = ? AND user_id = ? AND is_saved_affirmation = 1
        ''', (record_id, user_id))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted

    # ---------------- Fitness ----------------
    FITNESS_TABLES = {
        'body': ('body_measurements', ['date', 'weight_kg', 'fat_mass_kg', 'muscle_mass_kg', 'visceral_fat',
                                       'water_kg', 'bone_kg', 'bmr_kcal', 'metabolic_age', 'protein_pct', 'notes']),
        'food': ('food_logs', ['date', 'meal', 'item', 'portion', 'calories', 'protein_g']),
        'workout': ('workout_logs', ['date', 'exercise', 'sets', 'reps', 'weight_kg', 'duration_min', 'notes']),
    }

    def add_fitness_record(self, kind: str, user_id: int, data: Dict[str, Any]) -> int:
        table, cols = self.FITNESS_TABLES[kind]
        conn = self._get_connection()
        cursor = conn.cursor()
        values = [data.get(c) for c in cols]
        cursor.execute(
            f'INSERT INTO {table} (user_id, {", ".join(cols)}, created_at) VALUES (?, {", ".join("?" * len(cols))}, ?)',
            [user_id, *values, datetime.now().isoformat()])
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return new_id

    def get_fitness_records(self, kind: str, user_id: int, since: Optional[str] = None) -> List[Dict[str, Any]]:
        table, _ = self.FITNESS_TABLES[kind]
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        sql = f'SELECT * FROM {table} WHERE user_id = ?'
        params: List[Any] = [user_id]
        if since:
            sql += ' AND date >= ?'
            params.append(since)
        rows = conn.execute(sql + ' ORDER BY date, id', params).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def delete_fitness_record(self, kind: str, user_id: int, record_id: int) -> bool:
        table, _ = self.FITNESS_TABLES[kind]
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(f'DELETE FROM {table} WHERE id = ? AND user_id = ?', (record_id, user_id))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted

    def get_fitness_goal(self, user_id: int) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        row = conn.execute('SELECT * FROM fitness_goals WHERE user_id = ?', (user_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

    def save_fitness_goal(self, user_id: int, target_weight_kg: float,
                          calorie_target: Optional[float], protein_target_g: Optional[float]) -> None:
        conn = self._get_connection()
        conn.execute('''
            INSERT INTO fitness_goals (user_id, target_weight_kg, calorie_target, protein_target_g, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET target_weight_kg = excluded.target_weight_kg,
                calorie_target = excluded.calorie_target, protein_target_g = excluded.protein_target_g,
                updated_at = excluded.updated_at
        ''', (user_id, target_weight_kg, calorie_target, protein_target_g, datetime.now().isoformat()))
        conn.commit()
        conn.close()

    # ---------------- Life Wheel: daily 1-10 score per life area ----------------

    def save_life_scores(self, user_id: int, day: str, scores: List[Dict[str, Any]]) -> None:
        """Upsert one day's scores; each item is {'area', 'score', 'note'}."""
        conn = self._get_connection()
        now = datetime.now().isoformat()
        conn.executemany('''
            INSERT INTO life_wheel_scores (user_id, date, area, score, note, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, date, area) DO UPDATE SET score = excluded.score,
                note = excluded.note, updated_at = excluded.updated_at
        ''', [(user_id, day, s['area'], s['score'], s.get('note'), now) for s in scores])
        conn.commit()
        conn.close()

    def get_life_scores(self, user_id: int, since: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        sql = 'SELECT date, area, score, note FROM life_wheel_scores WHERE user_id = ?'
        params: List[Any] = [user_id]
        if since:
            sql += ' AND date >= ?'
            params.append(since)
        rows = conn.execute(sql + ' ORDER BY date, area', params).fetchall()
        conn.close()
        return [dict(r) for r in rows]


db_manager = DatabaseManager()

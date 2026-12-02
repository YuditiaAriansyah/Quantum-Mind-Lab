"""
Quantum Mind - Structured Logging Configuration
Provides JSON-formatted logging with request correlation and performance tracking.
"""

import os
import sys
import json
import uuid
import hashlib
import time
import logging
from datetime import datetime, timezone
from pathlib import Path
from functools import wraps
from flask import g, request
from typing import Optional, Dict, Any

LOGS_DIR = os.path.join(os.path.dirname(__file__), 'logs')
Path(LOGS_DIR).mkdir(parents=True, exist_ok=True)

LOG_FILE = os.path.join(LOGS_DIR, 'quantum_mind.log')
ERROR_LOG_FILE = os.path.join(LOGS_DIR, 'error_log.txt')
STARTUP_ERROR_FILE = os.path.join(LOGS_DIR, 'startup_errors.txt')


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'level': record.levelname,
            'message': record.getMessage(),
            'logger': record.name,
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }

        if hasattr(record, 'request_id'):
            log_data['request_id'] = record.request_id
        if hasattr(record, 'user_id'):
            log_data['user_id'] = record.user_id
        if hasattr(record, 'endpoint'):
            log_data['endpoint'] = record.endpoint
        if hasattr(record, 'duration_ms'):
            log_data['duration_ms'] = record.duration_ms
        if hasattr(record, 'error'):
            log_data['error'] = record.error
        if hasattr(record, 'extra_data'):
            log_data.update(record.extra_data)

        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_data)


def setup_logging():
    """Initialize structured logging with JSON formatter."""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(console_handler)

    file_handler = logging.FileHandler(LOG_FILE, mode='a', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(file_handler)

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance with the given name."""
    return logging.getLogger(name)


def hash_ip(ip: str) -> str:
    """Hash IP address for privacy compliance."""
    if not ip:
        return 'unknown'
    return hashlib.sha256(ip.encode()).hexdigest()[:16]


def hash_user_id(user_id: Any) -> str:
    """Hash user ID for logging."""
    if not user_id:
        return 'anonymous'
    return hashlib.sha256(str(user_id).encode()).hexdigest()[:12]


class MetricsCollector:
    """In-memory metrics collector for performance monitoring."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Reset all metrics."""
        self.total_predictions = 0
        self.total_requests = 0
        self.total_errors = 0
        self.total_duration_ms = 0.0
        self.prediction_durations = []
        self.request_durations = []
        self.vqc_fallback_count = 0
        self.rf_usage_count = 0
        self.start_time = time.time()
        self.consecutive_errors = 0
        self.last_error_time = None
        self.model_load_failures = 0

    def record_prediction(self, duration_ms: float, confidence: float, model_used: str, error: bool = False):
        """Record a prediction metric."""
        self.total_predictions += 1
        self.total_duration_ms += duration_ms
        self.prediction_durations.append(duration_ms)

        if len(self.prediction_durations) > 1000:
            self.prediction_durations = self.prediction_durations[-1000:]

        if 'VQC' in model_used:
            self.vqc_fallback_count += 1
        else:
            self.rf_usage_count += 1

        if error:
            self.consecutive_errors += 1
            self.last_error_time = time.time()
            if self.consecutive_errors >= 3:
                self._log_critical_error()
        else:
            self.consecutive_errors = 0

    def record_request(self, duration_ms: float, error: bool = False):
        """Record a request metric."""
        self.total_requests += 1
        self.request_durations.append(duration_ms)

        if len(self.request_durations) > 1000:
            self.request_durations = self.request_durations[-1000:]

        if error:
            self.total_errors += 1

    def record_model_load_failure(self):
        """Record a model load failure."""
        self.model_load_failures += 1
        self._write_startup_error()

    def _log_critical_error(self):
        """Log critical error after 3 consecutive failures."""
        logger = get_logger('quantum_mind.error')
        error_msg = f"CRITICAL: {self.consecutive_errors} consecutive prediction errors detected"
        logger.critical(error_msg, extra={
            'consecutive_errors': self.consecutive_errors,
            'extra_data': {
                'last_error_time': self.last_error_time,
                'total_predictions': self.total_predictions,
                'total_errors': self.total_errors
            }
        })
        self._write_error_log(error_msg)

    def _write_error_log(self, message: str):
        """Write error to error_log.txt."""
        try:
            with open(ERROR_LOG_FILE, 'a', encoding='utf-8') as f:
                timestamp = datetime.now(timezone.utc).isoformat()
                f.write(f"[{timestamp}] {message}\n")
        except Exception:
            pass

    def _write_startup_error(self):
        """Write startup error to startup_errors.txt."""
        try:
            with open(STARTUP_ERROR_FILE, 'a', encoding='utf-8') as f:
                timestamp = datetime.now(timezone.utc).isoformat()
                f.write(f"[{timestamp}] Model load failure detected\n")
        except Exception:
            pass

    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics."""
        uptime = time.time() - self.start_time
        avg_prediction_latency = (
            self.total_duration_ms / self.total_predictions
            if self.total_predictions > 0 else 0
        )
        avg_request_latency = (
            sum(self.request_durations) / len(self.request_durations)
            if self.request_durations else 0
        )
        error_rate = (
            (self.total_errors / self.total_requests * 100)
            if self.total_requests > 0 else 0
        )
        fallback_rate = (
            (self.vqc_fallback_count / self.total_predictions * 100)
            if self.total_predictions > 0 else 0
        )

        return {
            'total_predictions': self.total_predictions,
            'total_requests': self.total_requests,
            'total_errors': self.total_errors,
            'avg_prediction_latency_ms': round(avg_prediction_latency, 2),
            'avg_request_latency_ms': round(avg_request_latency, 2),
            'model_fallback_rate': round(fallback_rate, 2),
            'error_rate': round(error_rate, 2),
            'uptime_seconds': round(uptime, 1),
            'vqc_fallback_count': self.vqc_fallback_count,
            'rf_usage_count': self.rf_usage_count,
            'consecutive_errors': self.consecutive_errors,
            'model_load_failures': self.model_load_failures
        }

    def get_detailed_stats(self) -> Dict[str, Any]:
        """Get detailed 24h stats."""
        metrics = self.get_metrics()
        recent_predictions = self.prediction_durations[-100:] if self.prediction_durations else []
        recent_confidences = getattr(self, '_recent_confidences', [])

        avg_confidence = sum(recent_confidences) / len(recent_confidences) if recent_confidences else 0

        return {
            **metrics,
            'recent_prediction_count': len(recent_predictions),
            'avg_recent_confidence': round(avg_confidence, 2) if recent_confidences else None,
            'avg_recent_latency_ms': (
                round(sum(recent_predictions) / len(recent_predictions), 2)
                if recent_predictions else 0
            )
        }


metrics = MetricsCollector()


def log_prediction(logger: logging.Logger, user_id: int, features: Dict, prediction: str,
                   confidence: float, model_used: str, duration_ms: float, error: str = None):
    """Log a prediction request."""
    safe_features = {
        'sleep_hours': features.get('sleep_hours'),
        'heart_rate': features.get('heart_rate'),
        'activity_level': features.get('activity_level'),
        'stress_score': features.get('stress_score')
    }

    log_data = {
        'event': 'prediction',
        'user_id_hash': hash_user_id(user_id),
        'input_features': safe_features,
        'prediction': prediction,
        'confidence': confidence,
        'model_used': model_used,
        'duration_ms': round(duration_ms, 2)
    }

    if error:
        log_data['error'] = error
        logger.error(f"Prediction failed: {error}", extra={
            'event': 'prediction_error',
            **log_data
        })
        metrics.record_prediction(duration_ms, confidence, model_used, error=True)
    else:
        logger.info(f"Prediction: {prediction} ({confidence}%) with {model_used}", extra={
            **log_data
        })
        metrics.record_prediction(duration_ms, confidence, model_used, error=False)


def log_validation_error(logger: logging.Logger, errors: list, request_id: str):
    """Log validation errors."""
    logger.warning("Validation failed", extra={
        'event': 'validation_error',
        'request_id': request_id,
        'errors': errors
    })


def log_model_fallback(logger: logging.Logger, from_model: str, to_model: str, reason: str):
    """Log when model fallback is triggered."""
    logger.warning(f"Model fallback triggered: {from_model} -> {to_model}", extra={
        'event': 'model_fallback',
        'from_model': from_model,
        'to_model': to_model,
        'reason': reason
    })


def log_consecutive_error_critical(logger: logging.Logger, count: int):
    """Log critical alert for consecutive errors."""
    message = f"CRITICAL: {count} consecutive prediction errors"
    logger.critical(message, extra={
        'event': 'consecutive_errors',
        'consecutive_error_count': count
    })


def get_request_logger():
    """Get logger for request context."""
    return get_logger('quantum_mind.request')
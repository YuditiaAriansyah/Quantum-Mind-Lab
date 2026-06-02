/**
 * Quantum Mind - Constants & Configuration
 * Centralized constants for the entire application
 *
 * BEFORE: Constants scattered across files, hardcoded values
 * AFTER: Single source of truth with PSS_THRESHOLDS, STRESS_COLORS, HABITS, CHART_COLORS
 */

// PSS-10 Stress Score Thresholds (Clinical Standards)
export const PSS_THRESHOLDS = {
    LOW: 13,
    MODERATE: 26,
    HIGH: 40
};

// Stress Level Colors (for charts, badges, heatmaps)
export const STRESS_COLORS = {
    LOW: '#22C55E',
    MODERATE: '#F59E0B',
    HIGH: '#EF4444'
};

// Daily Micro-Habits Configuration
export const HABITS = [
    { id: 'meditation', label: 'Meditation', icon: '🧘' },
    { id: 'gratitude', label: 'Gratitude', icon: '🙏' },
    { id: 'exercise', label: 'Exercise', icon: '🏃' },
    { id: 'noscreen', label: 'No Screen', icon: '📵' },
    { id: 'water', label: 'Water', icon: '💧' }
];

// Chart Colors for Consistent Visualization
export const CHART_COLORS = [
    '#6366F1', // Primary indigo
    '#8B5CF6', // Purple
    '#EC4899', // Pink
    '#F59E0B', // Amber
    '#10B981', // Emerald
    '#0EA5E9', // Sky blue
    '#14B8A6', // Teal
    '#F97316'  // Orange
];

// Resilience Score Colors
export const RESILIENCE_COLORS = {
    LOW: '#8B5CF6',
    MODERATE: '#6366F1',
    HIGH: '#10B981'
};

// Stress Category Labels
export const STRESS_CATEGORIES = {
    LOW: {
        label: 'Low Stress',
        range: '0-13',
        description: 'Your perceived stress levels are within a healthy range.'
    },
    MODERATE: {
        label: 'Moderate Stress',
        range: '14-26',
        description: 'You are experiencing moderate levels of stress.'
    },
    HIGH: {
        label: 'High Stress',
        range: '27-40',
        description: 'Your stress levels are elevated. Consider seeking support.'
    }
};

// Resilience Category Labels
export const RESILIENCE_CATEGORIES = {
    LOW: {
        label: 'Building Resilience',
        range: '0-40',
        description: 'Focus on building coping strategies.'
    },
    MODERATE: {
        label: 'Moderate Resilience',
        range: '41-70',
        description: 'You have solid coping skills.'
    },
    HIGH: {
        label: 'Strong Resilience',
        range: '71-100',
        description: 'You bounce back well from challenges.'
    }
};

// Local Storage Keys
export const STORAGE_KEYS = {
    RESILIENCE_DATA: 'resilienceData',
    HABITS_DATA: 'habitsData',
    AFFIRMATIONS: 'affirmations',
    MORNING_CARD_DISMISSED: 'morningCardDismissed',
    REMINDER_DISMISSED: 'reminderDismissedTime',
    REMINDER_TIME: 'reminderTime',
    LOG_DATES: 'logDates',
    LAST_DAILY_LOG: 'lastDailyLog',
    ONBOARDING_COMPLETED: 'onboardingCompleted'
};

// API Endpoints
export const API_ENDPOINTS = {
    PREDICT: '/api/predict',
    HEALTH: '/api/health',
    MODEL_INFO: '/api/model-info',
    DATA_STATS: '/api/data-stats',
    USER_ENTRIES: '/api/user-entries',
    EXPORT_JSON: '/api/export/json',
    EXPORT_CSV: '/api/export/csv',
    WEEKLY_REPORT: '/api/weekly-report'
};

// PSS-10 Questions (Validated Questionnaire)
export const PSS_QUESTIONS = [
    { id: 1, text: 'In the last month, how often have you been upset because of something that happened unexpectedly?', reverse: false },
    { id: 2, text: 'In the last month, how often have you felt that you were unable to control the important things in your life?', reverse: false },
    { id: 3, text: 'In the last month, how often have you felt nervous and stressed?', reverse: false },
    { id: 4, text: 'In the last month, how often have you felt confident about your ability to handle your personal problems?', reverse: true },
    { id: 5, text: 'In the last month, how often have you felt that things were going your way?', reverse: true },
    { id: 6, text: 'In the last month, how often have you found that you could not cope with all the things you had to do?', reverse: false },
    { id: 7, text: 'In the last month, how often have you been able to control irritations in your life?', reverse: true },
    { id: 8, text: 'In the last month, how often have you felt that you were on top of things?', reverse: true },
    { id: 9, text: 'In the last month, how often have you been angered because of things that were outside of your control?', reverse: false },
    { id: 10, text: 'In the last month, how often have you felt difficulties were piling up so high that you could not overcome them?', reverse: false }
];

// Resilience Reflection Questions
export const RESILIENCE_QUESTIONS = [
    { id: 1, text: 'I was able to adapt to changes that came my way today.' },
    { id: 2, text: 'I bounced back quickly from setbacks or difficulties today.' },
    { id: 3, text: 'I felt I could handle whatever came my way today.' },
    { id: 4, text: 'I was able to maintain a positive outlook even during tough moments today.' },
    { id: 5, text: 'I felt supported and connected to others today.' }
];

// Morning Affirmation Quotes
export const MORNING_QUOTES = [
    "Today is a new opportunity to grow and learn. Embrace it with open arms.",
    "You are capable of handling whatever comes your way today.",
    "Progress, not perfection. Every small step counts.",
    "Your well-being matters. Take time to breathe and be present.",
    "You have overcome challenges before, and you will overcome them again.",
    "This moment is an opportunity for a fresh start.",
    "Trust in your ability to navigate through difficulties.",
    "You deserve moments of peace and joy throughout your day.",
    "Every day is a chance to be a little better than yesterday.",
    "Your feelings are valid, but they don't have to control you."
];

// Input Validation Rules
export const VALIDATION = {
    SLEEP_HOURS: { min: 3, max: 10 },
    HEART_RATE: { min: 50, max: 120 },
    ACTIVITY_LEVEL: { min: 1, max: 5 },
    STRESS_SCORE: { min: 0, max: 40 },
    RESILIENCE_SCORE: { min: 0, max: 100 }
};

// UI Configuration
export const UI = {
    WEEK_DAYS: ['S', 'M', 'T', 'W', 'T', 'F', 'S'],
    WEEK_DAYS_FULL: ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
    MONTHS_FULL: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    ANIMATION_DURATION: 300,
    DEBOUNCE_DELAY: 250
};

// Legacy export for backward compatibility
const QuantumMindConstants = {
    PSS_THRESHOLDS,
    STRESS_COLORS,
    RESILIENCE_COLORS,
    HABITS,
    CHART_COLORS,
    STRESS_CATEGORIES,
    RESILIENCE_CATEGORIES,
    STORAGE_KEYS,
    API_ENDPOINTS,
    PSS_QUESTIONS,
    RESILIENCE_QUESTIONS,
    MORNING_QUOTES,
    VALIDATION,
    UI
};

if (typeof window !== 'undefined') {
    window.QuantumMindConstants = QuantumMindConstants;
}
if (typeof module !== 'undefined' && module.exports) {
    module.exports = QuantumMindConstants;
}

export default QuantumMindConstants;
/**
 * Quantum Mind - AppContext
 * React Context API pattern implementation for vanilla JavaScript
 *
 * BEFORE: Prop drilling, scattered localStorage calls, no single source of truth
 * AFTER: Single AppContext with currentUser, dailyRecords[], habitStreak data, affirmations[]
 *
 * Usage:
 *   const context = AppContext.getContext();
 *   const state = context.getState();
 *   context.subscribe((newState, oldState) => { ... });
 */

/**
 * Creates a singleton context instance similar to React's Context API
 * This eliminates prop drilling between components
 */
class AppContext {
    constructor() {
        this._state = {
            currentUser: {
                id: null,
                createdAt: null
            },
            dailyRecords: {},
            habitStreaks: {},
            affirmations: [],
            isLoading: false,
            isOnboarded: false,
            error: null,
            reminderTime: '20:00',
            loggingStreak: 0,
            lastLogDate: null,
            qmlModelLoading: false
        };

        this._subscribers = new Set();
        this._init();
    }

    _init() {
        this._loadPersistedState();

        this.subscribe((state, prevState) => {
            this._persistState();
        });
    }

    _loadPersistedState() {
        const C = window.QuantumMindConstants || {};

        const resilienceData = this._getFromStorage(C.STORAGE_KEYS?.RESILIENCE_DATA || 'resilienceData', {});
        if (Object.keys(resilienceData).length > 0) {
            this._state.dailyRecords = resilienceData;
        }

        const habitsData = this._getFromStorage(C.STORAGE_KEYS?.HABITS_DATA || 'habitsData', {});
        if (Object.keys(habitsData).length > 0) {
            this._state.habitStreaks = habitsData;
        }

        const affirmations = this._getFromStorage(C.STORAGE_KEYS?.AFFIRMATIONS || 'affirmations', []);
        this._state.affirmations = affirmations;

        const onboarded = localStorage.getItem(C.STORAGE_KEYS?.ONBOARDING_COMPLETED || 'onboardingCompleted');
        this._state.isOnboarded = onboarded === 'true';

        const reminderTime = this._getFromStorage(C.STORAGE_KEYS?.REMINDER_TIME || 'reminderTime', '20:00');
        this._state.reminderTime = reminderTime;
    }

    _persistState() {
        const C = window.QuantumMindConstants || {};

        this._saveToStorage(C.STORAGE_KEYS?.RESILIENCE_DATA || 'resilienceData', this._state.dailyRecords);
        this._saveToStorage(C.STORAGE_KEYS?.HABITS_DATA || 'habitsData', this._state.habitStreaks);
        this._saveToStorage(C.STORAGE_KEYS?.AFFIRMATIONS || 'affirmations', this._state.affirmations);
        this._saveToStorage(C.STORAGE_KEYS?.REMINDER_TIME || 'reminderTime', this._state.reminderTime);
    }

    getState() {
        return { ...this._state };
    }

    get(key) {
        return this._state[key];
    }

    setState(updates) {
        const prevState = { ...this._state };

        if (typeof updates === 'function') {
            this._state = updates(this._state);
        } else {
            this._state = { ...this._state, ...updates };
        }

        this._notifySubscribers(prevState);
        return this._state;
    }

    subscribe(callback) {
        this._subscribers.add(callback);
        return () => {
            this._subscribers.delete(callback);
        };
    }

    _notifySubscribers(prevState) {
        this._subscribers.forEach(callback => {
            try {
                callback(this._state, prevState);
            } catch (error) {
                console.error('AppContext subscriber error:', error);
            }
        });
    }

    // ===== Daily Record Operations =====
    getDateKey(date = new Date()) {
        const d = new Date(date);
        return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    }

    getDailyRecord(date = new Date()) {
        const dateKey = this.getDateKey(date);
        return this._state.dailyRecords[dateKey] || null;
    }

    saveDailyRecord(date = new Date(), data) {
        const dateKey = this.getDateKey(date);
        const existing = this._state.dailyRecords[dateKey] || {};

        this.setState({
            dailyRecords: {
                ...this._state.dailyRecords,
                [dateKey]: {
                    ...existing,
                    ...data,
                    date: dateKey,
                    updatedAt: new Date().toISOString()
                }
            }
        });

        return this._state.dailyRecords[dateKey];
    }

    getAllDailyRecords() {
        return { ...this._state.dailyRecords };
    }

    getRecordsInRange(startDate, endDate) {
        const startKey = this.getDateKey(startDate);
        const endKey = this.getDateKey(endDate);

        return Object.entries(this._state.dailyRecords)
            .filter(([key]) => key >= startKey && key <= endKey)
            .reduce((acc, [key, value]) => {
                acc[key] = value;
                return acc;
            }, {});
    }

    // ===== Habit Operations =====
    getHabitData(habitId, date = new Date()) {
        const dateKey = this.getDateKey(date);
        return this._state.habitStreaks[habitId]?.[dateKey] || false;
    }

    setHabitData(habitId, date = new Date(), completed = true) {
        const dateKey = this.getDateKey(date);

        this.setState({
            habitStreaks: {
                ...this._state.habitStreaks,
                [habitId]: {
                    ...(this._state.habitStreaks[habitId] || {}),
                    [dateKey]: completed
                }
            }
        });
    }

    getHabitStreak(habitId) {
        const habitData = this._state.habitStreaks[habitId] || {};
        const today = new Date();
        today.setHours(0, 0, 0, 0);

        let streak = 0;

        for (let i = 0; i < 365; i++) {
            const checkDate = new Date(today);
            checkDate.setDate(today.getDate() - i);
            const dateKey = this.getDateKey(checkDate);

            if (habitData[dateKey]) {
                streak++;
            } else if (i > 0) {
                break;
            }
        }

        return streak;
    }

    getWeekHabits(habitId) {
        const weekDates = [];
        const today = new Date();

        for (let i = 6; i >= 0; i--) {
            const date = new Date(today);
            date.setDate(today.getDate() - i);
            weekDates.push({
                date: date,
                dateKey: this.getDateKey(date),
                completed: this.getHabitData(habitId, date)
            });
        }

        return weekDates;
    }

    // ===== Affirmation Operations =====
    addAffirmation(text) {
        const affirmation = {
            id: Date.now(),
            text: text,
            date: new Date().toISOString(),
            favorite: false
        };

        this.setState({
            affirmations: [affirmation, ...this._state.affirmations]
        });

        return affirmation;
    }

    toggleAffirmationFavorite(id) {
        const affirmations = this._state.affirmations.map(aff => {
            if (aff.id === id) {
                return { ...aff, favorite: !aff.favorite };
            }
            return aff;
        });

        this.setState({ affirmations });
    }

    deleteAffirmation(id) {
        this.setState({
            affirmations: this._state.affirmations.filter(aff => aff.id !== id)
        });
    }

    getAffirmations() {
        return [...this._state.affirmations];
    }

    getFavoriteAffirmations() {
        return this._state.affirmations.filter(aff => aff.favorite);
    }

    // ===== Loading State =====
    setLoading(isLoading) {
        this.setState({ isLoading });
    }

    isLoading() {
        return this._state.isLoading;
    }

    setQmlModelLoading(isLoading) {
        this.setState({ qmlModelLoading: isLoading });
    }

    isQmlModelLoading() {
        return this._state.qmlModelLoading;
    }

    // ===== Error Handling =====
    setError(error) {
        this.setState({ error });
    }

    clearError() {
        this.setState({ error: null });
    }

    getError() {
        return this._state.error;
    }

    // ===== Logging Streak =====
    recordLog() {
        const C = window.QuantumMindConstants || {};
        const today = new Date().toDateString();
        const logDates = this._getFromStorage(C.STORAGE_KEYS?.LOG_DATES || 'logDates', []);

        if (!logDates.includes(today)) {
            logDates.push(today);
            this._saveToStorage(C.STORAGE_KEYS?.LOG_DATES || 'logDates', logDates);
        }

        this._saveToStorage(C.STORAGE_KEYS?.LAST_DAILY_LOG || 'lastDailyLog', today);

        const sortedDates = logDates.sort().reverse();
        const todayDate = new Date();
        todayDate.setHours(0, 0, 0, 0);

        let streak = 0;
        let checkDate = new Date(todayDate);

        for (let i = 0; i < 365; i++) {
            const dateStr = checkDate.toDateString();
            if (sortedDates.includes(dateStr)) {
                streak++;
                checkDate.setDate(checkDate.getDate() - 1);
            } else if (i === 0) {
                checkDate.setDate(checkDate.getDate() - 1);
                if (sortedDates.includes(checkDate.toDateString())) {
                    this.setState({ loggingStreak: 0 });
                    return 0;
                }
                break;
            } else {
                break;
            }
        }

        this.setState({ loggingStreak: streak, lastLogDate: today });
        return streak;
    }

    getLoggingStreak() {
        return this._state.loggingStreak;
    }

    // ===== Weekly Stats =====
    getWeeklyStats() {
        const today = new Date();
        const weekAgo = new Date(today);
        weekAgo.setDate(today.getDate() - 7);

        const weekRecords = this.getRecordsInRange(weekAgo, today);
        const recordCount = Object.keys(weekRecords).length;

        if (recordCount === 0) {
            return {
                avgStress: null,
                avgResilience: null,
                avgSleep: null,
                recordCount,
                daysUntilWeekly: 7
            };
        }

        let totalStress = 0;
        let totalResilience = 0;
        let totalSleep = 0;
        let validStress = 0;
        let validResilience = 0;
        let validSleep = 0;

        Object.values(weekRecords).forEach(record => {
            if (record.stress !== undefined && record.stress !== null) {
                totalStress += record.stress;
                validStress++;
            }
            if (record.resilience !== undefined && record.resilience !== null) {
                totalResilience += record.resilience;
                validResilience++;
            }
            if (record.sleep !== undefined && record.sleep !== null) {
                totalSleep += record.sleep;
                validSleep++;
            }
        });

        return {
            avgStress: validStress > 0 ? (totalStress / validStress).toFixed(1) : null,
            avgResilience: validResilience > 0 ? Math.round(totalResilience / validResilience) : null,
            avgSleep: validSleep > 0 ? (totalSleep / validSleep).toFixed(1) : null,
            recordCount,
            daysUntilWeekly: Math.max(0, 7 - recordCount)
        };
    }

    // ===== Utility Methods =====
    _getFromStorage(key, defaultValue) {
        try {
            const item = localStorage.getItem(key);
            return item ? JSON.parse(item) : defaultValue;
        } catch {
            return defaultValue;
        }
    }

    _saveToStorage(key, value) {
        try {
            localStorage.setItem(key, JSON.stringify(value));
        } catch (error) {
            console.error('Storage error:', error);
        }
    }

    checkOnboarding() {
        const C = window.QuantumMindConstants || {};
        const onboarded = localStorage.getItem(C.STORAGE_KEYS?.ONBOARDING_COMPLETED || 'onboardingCompleted');
        return onboarded === 'true';
    }

    completeOnboarding(reminderTime = '20:00') {
        this.setState({
            isOnboarded: true,
            reminderTime
        });
        const C = window.QuantumMindConstants || {};
        localStorage.setItem(C.STORAGE_KEYS?.ONBOARDING_COMPLETED || 'onboardingCompleted', 'true');
    }

    reset() {
        this._state = {
            currentUser: { id: null, createdAt: null },
            dailyRecords: {},
            habitStreaks: {},
            affirmations: [],
            isLoading: false,
            isOnboarded: false,
            error: null,
            reminderTime: '20:00',
            loggingStreak: 0,
            lastLogDate: null,
            qmlModelLoading: false
        };

        const C = window.QuantumMindConstants || {};
        Object.values(C.STORAGE_KEYS || {}).forEach(key => {
            localStorage.removeItem(key);
        });

        this._notifySubscribers({});
    }

    static getInstance() {
        if (!AppContext._instance) {
            AppContext._instance = new AppContext();
        }
        return AppContext._instance;
    }

    static getContext() {
        return AppContext.getInstance();
    }
}

AppContext._instance = null;

const appContext = AppContext.getContext();

if (typeof window !== 'undefined') {
    window.AppContext = AppContext;
    window.appContext = appContext;
}

export { AppContext, appContext };
export default appContext;
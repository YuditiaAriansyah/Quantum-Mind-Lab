/**
 * Quantum Mind - Custom Hooks
 * Reusable custom hooks for state management and data operations
 *
 * BEFORE: Mixed logic in components, duplicate code for storage access
 * AFTER: Clean, reusable hooks: useLocalStorage, useDailyRecord, useStreak, useWeeklyStats
 *
 * Usage:
 *   const { value, setValue, remove } = useLocalStorage('key', defaultValue);
 *   const { record, save, update, getToday } = useDailyRecord();
 *   const { streak, increment, reset } = useStreak('meditation');
 *   const { avgStress, avgResilience, weeklyRecords } = useWeeklyStats();
 */

/**
 * useLocalStorage - Persistent data operations
 * Manages reading, writing, and removing items from localStorage with automatic JSON serialization
 *
 * BEFORE:
 *   const data = JSON.parse(localStorage.getItem('key') || '{}');
 *   localStorage.setItem('key', JSON.stringify(newData));
 *
 * AFTER:
 *   const { value, setValue, remove } = useLocalStorage('key', {});
 *   setValue(newData); // Auto-serializes to JSON
 */
function useLocalStorage(key, initialValue) {
    const getValue = () => {
        try {
            const item = localStorage.getItem(key);
            return item ? JSON.parse(item) : initialValue;
        } catch (error) {
            console.error(`useLocalStorage error reading ${key}:`, error);
            return initialValue;
        }
    };

    const setValue = (value) => {
        try {
            localStorage.setItem(key, JSON.stringify(value));
            return true;
        } catch (error) {
            console.error(`useLocalStorage error writing ${key}:`, error);
            return false;
        }
    };

    const removeValue = () => {
        try {
            localStorage.removeItem(key);
            return true;
        } catch (error) {
            console.error(`useLocalStorage error removing ${key}:`, error);
            return false;
        }
    };

    return {
        value: getValue(),
        setValue,
        remove: removeValue,
        refresh: getValue
    };
}

/**
 * useDailyRecord - Today's data operations
 * Handles getting, saving, and updating today's record
 *
 * BEFORE:
 *   const today = getDateKey();
 *   const data = JSON.parse(localStorage.getItem('dailyData') || '{}');
 *   data[today] = { ...data[today], ...newData };
 *   localStorage.setItem('dailyData', JSON.stringify(data));
 *
 * AFTER:
 *   const { getToday, save, update } = useDailyRecord();
 *   save({ stress: 15, resilience: 70 });
 *   update({ heart_rate: 72 }); // Merges with existing
 */
function useDailyRecord() {
    const STORAGE_KEY = 'resilienceData';

    const getDateKey = (date = new Date()) => {
        const d = new Date(date);
        return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    };

    const getAllRecords = () => {
        try {
            const data = localStorage.getItem(STORAGE_KEY);
            return data ? JSON.parse(data) : {};
        } catch {
            return {};
        }
    };

    const saveAllRecords = (records) => {
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(records));
        } catch (error) {
            console.error('Error saving daily records:', error);
        }
    };

    const getToday = () => {
        const today = getDateKey();
        const records = getAllRecords();
        return records[today] || null;
    };

    const save = (data) => {
        const today = getDateKey();
        const records = getAllRecords();

        records[today] = {
            ...records[today],
            ...data,
            date: today,
            updatedAt: new Date().toISOString()
        };

        saveAllRecords(records);
        return records[today];
    };

    const update = (data) => {
        return save(data);
    };

    const getRecord = (date = new Date()) => {
        const dateKey = getDateKey(date);
        const records = getAllRecords();
        return records[dateKey] || null;
    };

    const getRecordsInRange = (startDate, endDate) => {
        const startKey = getDateKey(startDate);
        const endKey = getDateKey(endDate);
        const records = getAllRecords();

        return Object.entries(records)
            .filter(([key]) => key >= startKey && key <= endKey)
            .reduce((acc, [key, value]) => {
                acc[key] = value;
                return acc;
            }, {});
    };

    const deleteToday = () => {
        const today = getDateKey();
        const records = getAllRecords();
        delete records[today];
        saveAllRecords(records);
    };

    return {
        getToday,
        save,
        update,
        getRecord,
        getRecordsInRange,
        getAllRecords,
        deleteToday,
        getDateKey
    };
}

/**
 * useStreak - Habit streak calculation
 * Calculates and returns streak count for any habit
 *
 * BEFORE:
 *   function calculateStreak(habitId) {
 *     const habitsData = JSON.parse(localStorage.getItem('habitsData') || '{}');
 *     const habitData = habitsData[habitId] || {};
 *     let streak = 0;
 *     for (let i = 0; i < 365; i++) { ... }
 *     return streak;
 *   }
 *
 * AFTER:
 *   const { streak, weekData, isCompletedToday } = useStreak('meditation');
 *   console.log(streak); // 5 (days)
 */
function useStreak(habitKey) {
    const STORAGE_KEY = 'habitsData';

    const getDateKey = (date = new Date()) => {
        const d = new Date(date);
        return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    };

    const getHabitsData = () => {
        try {
            const data = localStorage.getItem(STORAGE_KEY);
            return data ? JSON.parse(data) : {};
        } catch {
            return {};
        }
    };

    const saveHabitsData = (data) => {
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
        } catch (error) {
            console.error('Error saving habits data:', error);
        }
    };

    const calculateStreak = (habitId) => {
        const habitsData = getHabitsData();
        const habitData = habitsData[habitId] || {};
        const today = new Date();
        today.setHours(0, 0, 0, 0);

        let streak = 0;

        for (let i = 0; i < 365; i++) {
            const checkDate = new Date(today);
            checkDate.setDate(today.getDate() - i);
            const dateKey = getDateKey(checkDate);

            if (habitData[dateKey]) {
                streak++;
            } else if (i > 0) {
                break;
            }
        }

        return streak;
    };

    const getStreak = () => {
        return calculateStreak(habitKey);
    };

    const isCompletedToday = () => {
        const today = getDateKey();
        const habitsData = getHabitsData();
        return !!(habitsData[habitKey]?.[today]);
    };

    const toggleToday = (completed = true) => {
        const today = getDateKey();
        const habitsData = getHabitsData();

        if (!habitsData[habitKey]) {
            habitsData[habitKey] = {};
        }

        habitsData[habitKey][today] = completed;
        saveHabitsData(habitsData);

        return {
            streak: calculateStreak(habitKey),
            completed
        };
    };

    const getWeekData = () => {
        const weekDates = [];
        const today = new Date();
        const habitsData = getHabitsData();
        const habitData = habitsData[habitKey] || {};

        for (let i = 6; i >= 0; i--) {
            const date = new Date(today);
            date.setDate(today.getDate() - i);
            const dateKey = getDateKey(date);
            weekDates.push({
                date,
                dateKey,
                completed: !!habitData[dateKey]
            });
        }

        return weekDates;
    };

    const getLongestStreak = () => {
        const habitsData = getHabitsData();
        const habitData = habitsData[habitKey] || {};
        const dates = Object.keys(habitData).sort();

        if (dates.length === 0) return 0;

        let longestStreak = 0;
        let currentStreak = 0;
        let prevDate = null;

        dates.forEach(dateKey => {
            if (!habitData[dateKey]) return;

            if (prevDate) {
                const prev = new Date(prevDate);
                const curr = new Date(dateKey);
                const diffDays = Math.round((curr - prev) / (1000 * 60 * 60 * 24));

                if (diffDays === 1) {
                    currentStreak++;
                } else {
                    currentStreak = 1;
                }
            } else {
                currentStreak = 1;
            }

            longestStreak = Math.max(longestStreak, currentStreak);
            prevDate = dateKey;
        });

        return longestStreak;
    };

    return {
        streak: getStreak(),
        weekData: getWeekData(),
        isCompletedToday: isCompletedToday(),
        toggle: toggleToday,
        refresh: () => ({
            streak: getStreak(),
            weekData: getWeekData(),
            isCompletedToday: isCompletedToday()
        }),
        getLongestStreak
    };
}

/**
 * useWeeklyStats - Weekly statistics computation
 * Computes weekly averages and comparisons
 *
 * BEFORE:
 *   const records = JSON.parse(localStorage.getItem('resilienceData') || '{}');
 *   const today = new Date();
 *   const weekAgo = new Date(today);
 *   weekAgo.setDate(today.getDate() - 7);
 *   // Manual iteration and calculation...
 *
 * AFTER:
 *   const { avgStress, avgResilience, avgSleep, weeklyRecords, comparison } = useWeeklyStats();
 *   console.log(avgStress); // 18.5
 */
function useWeeklyStats() {
    const STORAGE_KEY = 'resilienceData';

    const getDateKey = (date = new Date()) => {
        const d = new Date(date);
        return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    };

    const getAllRecords = () => {
        try {
            const data = localStorage.getItem(STORAGE_KEY);
            return data ? JSON.parse(data) : {};
        } catch {
            return {};
        }
    };

    const getWeekRecords = () => {
        const today = new Date();
        const weekAgo = new Date(today);
        weekAgo.setDate(today.getDate() - 7);

        const startKey = getDateKey(weekAgo);
        const endKey = getDateKey(today);
        const records = getAllRecords();

        return Object.entries(records)
            .filter(([key]) => key >= startKey && key <= endKey)
            .reduce((acc, [key, value]) => {
                acc[key] = value;
                return acc;
            }, {});
    };

    const getPrevWeekRecords = () => {
        const today = new Date();
        const weekAgo = new Date(today);
        weekAgo.setDate(today.getDate() - 7);
        const twoWeeksAgo = new Date(weekAgo);
        twoWeeksAgo.setDate(weekAgo.getDate() - 7);

        const startKey = getDateKey(twoWeeksAgo);
        const endKey = getDateKey(weekAgo);
        endKey.setDate(endKey.getDate() - 1);
        const records = getAllRecords();

        return Object.entries(records)
            .filter(([key]) => key >= startKey && key <= getDateKey(endKey))
            .reduce((acc, [key, value]) => {
                acc[key] = value;
                return acc;
            }, {});
    };

    const computeAverages = (records) => {
        const recordCount = Object.keys(records).length;

        if (recordCount === 0) {
            return {
                avgStress: null,
                avgResilience: null,
                avgSleep: null,
                avgHeartRate: null,
                avgActivity: null,
                recordCount
            };
        }

        let totalStress = 0;
        let totalResilience = 0;
        let totalSleep = 0;
        let totalHeartRate = 0;
        let totalActivity = 0;
        let validStress = 0;
        let validResilience = 0;
        let validSleep = 0;
        let validHeartRate = 0;
        let validActivity = 0;

        Object.values(records).forEach(record => {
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
            if (record.heart_rate !== undefined && record.heart_rate !== null) {
                totalHeartRate += record.heart_rate;
                validHeartRate++;
            }
            if (record.activity_level !== undefined && record.activity_level !== null) {
                totalActivity += record.activity_level;
                validActivity++;
            }
        });

        return {
            avgStress: validStress > 0 ? (totalStress / validStress).toFixed(1) : null,
            avgResilience: validResilience > 0 ? Math.round(totalResilience / validResilience) : null,
            avgSleep: validSleep > 0 ? (totalSleep / validSleep).toFixed(1) : null,
            avgHeartRate: validHeartRate > 0 ? Math.round(totalHeartRate / validHeartRate) : null,
            avgActivity: validActivity > 0 ? (totalActivity / validActivity).toFixed(1) : null,
            recordCount
        };
    };

    const getComparison = () => {
        const currentWeek = getWeekRecords();
        const prevWeek = getPrevWeekRecords();

        const current = computeAverages(currentWeek);
        const previous = computeAverages(prevWeek);

        const compare = (curr, prev) => {
            if (curr === null || prev === null || prev === 0) return null;
            return ((curr - prev) / prev * 100).toFixed(1);
        };

        return {
            stressChange: compare(parseFloat(current.avgStress), parseFloat(previous.avgStress)),
            resilienceChange: compare(parseFloat(current.avgResilience), parseFloat(previous.avgResilience)),
            sleepChange: compare(parseFloat(current.avgSleep), parseFloat(previous.avgSleep)),
            currentWeek: current,
            previousWeek: previous,
            trend: current.avgStress !== null && previous.avgStress !== null
                ? (parseFloat(current.avgStress) < parseFloat(previous.avgStress) ? 'improving' : 'declining')
                : 'unknown'
        };
    };

    const weeklyRecords = getWeekRecords();
    const averages = computeAverages(weeklyRecords);
    const comparison = getComparison();

    return {
        ...averages,
        weeklyRecords,
        prevWeekRecords: getPrevWeekRecords(),
        comparison,
        daysUntilWeekly: Math.max(0, 7 - averages.recordCount),
        hasEnoughData: averages.recordCount >= 7
    };
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { useLocalStorage, useDailyRecord, useStreak, useWeeklyStats };
}

// Export for ES modules
if (typeof window !== 'undefined') {
    window.useLocalStorage = useLocalStorage;
    window.useDailyRecord = useDailyRecord;
    window.useStreak = useStreak;
    window.useWeeklyStats = useWeeklyStats;
}

export { useLocalStorage, useDailyRecord, useStreak, useWeeklyStats };
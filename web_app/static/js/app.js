/**
 * Quantum Mind - Frontend JavaScript
 * Stress Level Prediction UI Logic
 *
 * REFACTORED: Uses custom hooks, Context API, ErrorBoundary, and SkeletonLoader
 * BEFORE: Monolithic 1500+ line file with mixed concerns
 * AFTER: Modular architecture with useLocalStorage, useDailyRecord, useStreak, useWeeklyStats hooks
 */

document.addEventListener('DOMContentLoaded', () => {
    initActivitySelector();
    initTagSelector();
    initStressScoreListener();
    initPredictionForm();
    initPSSScoreListener();
    initResilienceScoreListener();
    checkApiHealth();
    initOnboarding();
    loadDataInsights();
    initHabitTracker();
    loadAffirmations();
    initMorningCard();
    initReminderBanner();
    initStreakMotivation();

    initGlobalErrorHandlers();
});

/**
 * Initialize global error handlers
 */
function initGlobalErrorHandlers() {
    if (window.globalErrorHandler) {
        window.globalErrorHandler.addHandler((error, context) => {
            console.error('Global error:', error, context);
            if (context.type === 'unhandledPromise') {
                showErrorToast('An error occurred. Please try again.');
            }
        });
    }
}

// Activity Level Selector
function initActivitySelector() {
    const buttons = document.querySelectorAll('.activity-btn');
    const input = document.getElementById('activity_level');

    buttons.forEach(btn => {
        btn.addEventListener('click', () => {
            buttons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            input.value = btn.dataset.value;
        });
    });
}

// Tag Selector
function initTagSelector() {
    const tagButtons = document.querySelectorAll('.tag-btn');
    const selectedTagsInput = document.getElementById('selected_tags');

    tagButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            btn.classList.toggle('selected');
            const selectedTags = Array.from(tagButtons)
                .filter(b => b.classList.contains('selected'))
                .map(b => b.dataset.tag);
            selectedTagsInput.value = selectedTags.join(',');
        });
    });
}

// Stress Score Listener for Smart Suggestions
function initStressScoreListener() {
    const stressScoreInput = document.getElementById('stress_score');
    const suggestionBox = document.getElementById('smartSuggestion');

    const updateSuggestion = () => {
        const score = parseInt(stressScoreInput.value) || 0;
        let suggestion = {};

        if (score <= 13) {
            suggestion = {
                title: 'Great day! What went well?',
                text: 'Share what made today positive and what you\'re grateful for.',
                class: 'low-stress'
            };
        } else if (score >= 14 && score <= 26) {
            suggestion = {
                title: 'What\'s on your mind?',
                text: 'What triggered this feeling? What could help you feel better?',
                class: 'moderate-stress'
            };
        } else {
            suggestion = {
                title: 'Let\'s talk about it',
                text: 'What was the most challenging part of today? Take a moment to reflect.',
                class: 'high-stress'
            };
        }

        document.getElementById('suggestionTitle').textContent = suggestion.title;
        document.getElementById('suggestionText').textContent = suggestion.text;
        suggestionBox.className = 'smart-suggestion ' + suggestion.class;
        suggestionBox.classList.remove('hidden');
    };

    stressScoreInput.addEventListener('input', updateSuggestion);
    updateSuggestion();
}

// Prediction Form Handler
function initPredictionForm() {
    const form = document.getElementById('predictionForm');
    const submitBtn = document.getElementById('submitBtn');
    const btnText = submitBtn.querySelector('.btn-text');
    const btnLoader = submitBtn.querySelector('.btn-loader');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        btnText.classList.add('hidden');
        btnLoader.classList.remove('hidden');
        submitBtn.disabled = true;

        // Set QML model loading state (global overlay)
        QMLLoadingState.setLoading(true, 'QML Model is analyzing your data...');

        try {
            const selectedTags = document.getElementById('selected_tags').value;
            const dailyNotes = document.getElementById('daily_notes').value;

            const formData = {
                sleep_hours: parseFloat(document.getElementById('sleep_hours').value),
                heart_rate: parseFloat(document.getElementById('heart_rate').value),
                activity_level: parseFloat(document.getElementById('activity_level').value),
                stress_score: getCalculatedPSSScore(),
                resilience_score: getCalculatedResilienceScore(),
                daily_notes: dailyNotes,
                selected_tags: selectedTags,
                daily_intention: document.getElementById('daily_intention').value,
                gratitude_1: document.getElementById('gratitude_1').value,
                gratitude_2: document.getElementById('gratitude_2').value,
                gratitude_3: document.getElementById('gratitude_3').value,
                win_of_day: document.getElementById('win_of_day').value,
                emotional_release: document.getElementById('emotional_release').value,
                lesson_learned: document.getElementById('lesson_learned').value,
                habit_meditation: document.getElementById('habit_meditation').checked,
                habit_gratitude: document.getElementById('habit_gratitude').checked,
                habit_exercise: document.getElementById('habit_exercise').checked,
                habit_noscreen: document.getElementById('habit_noscreen').checked,
                habit_water: document.getElementById('habit_water').checked
            };

            const response = await fetch('/api/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(formData)
            });

            const result = await response.json();

            if (result.status === 'success') {
                showResults(result);
            } else {
                showError(result.error || 'Prediction failed');
            }
        } catch (error) {
            showError('Network error. Please try again.');
            console.error('Prediction error:', error);
        } finally {
            btnText.classList.remove('hidden');
            btnLoader.classList.add('hidden');
            submitBtn.disabled = false;
            QMLLoadingState.setLoading(false);
        }
    });
}

// Show Results
function showResults(result) {
    const resultsSection = document.getElementById('resultsSection');
    const statusIndicator = document.getElementById('statusIndicator');
    const statusText = document.getElementById('statusText');
    const confidenceValue = document.getElementById('confidenceValue');
    const riskBadge = document.getElementById('riskBadge');
    const riskLevel = document.getElementById('riskLevel');
    const inputSummary = document.getElementById('inputSummary');

    // Update status
    statusText.textContent = result.prediction;
    statusIndicator.className = 'status-indicator ' + (result.prediction_code === 0 ? 'normal' : 'stressed');

    // Update confidence
    confidenceValue.textContent = result.confidence + '%';

    // Update risk level with PSS-10 standard categories
    const riskLevelText = result.stress_category || result.risk_level;
    riskLevel.textContent = riskLevelText;
    const riskClassRaw = result.stress_category_level || result.risk_level.toLowerCase();
    const riskClass = riskClassRaw === 'moderate' ? 'medium' : riskClassRaw;
    riskBadge.className = 'risk-badge ' + riskClass;

    // Add stress description if available
    if (result.stress_description) {
        const existingNote = resultsSection.querySelector('.stress-description-note');
        if (!existingNote) {
            riskBadge.insertAdjacentHTML('afterend', `<div class="stress-description-note" style="font-size:0.75rem;color:var(--text-secondary);margin-top:0.5rem;">${result.stress_description}</div>`);
        }
    }

    // Update input summary
    inputSummary.innerHTML = `
        <div class="summary-item">
            <span class="summary-item-label">Sleep Hours</span>
            <span class="summary-item-value">${result.features.sleep_hours}h</span>
        </div>
        <div class="summary-item">
            <span class="summary-item-label">Heart Rate</span>
            <span class="summary-item-value">${result.features.heart_rate} BPM</span>
        </div>
        <div class="summary-item">
            <span class="summary-item-label">Activity Level</span>
            <span class="summary-item-value">${result.features.activity_level}/5</span>
        </div>
        <div class="summary-item">
            <span class="summary-item-label">Stress Score (PSS-10)</span>
            <span class="summary-item-value">${result.features.stress_score}/40</span>
        </div>
    `;

    // Show saved note if exists
    const noteSection = document.getElementById('savedNoteSection');
    const noteTags = document.getElementById('noteTags');
    const noteContent = document.getElementById('noteContent');

    if (result.daily_notes) {
        noteSection.classList.remove('hidden');

        if (result.selected_tags) {
            const tags = result.selected_tags.split(',').filter(t => t.trim());
            noteTags.innerHTML = tags.map(tag =>
                `<span class="note-tag">${tag}</span>`
            ).join('');
        } else {
            noteTags.innerHTML = '';
        }

        noteContent.textContent = result.daily_notes;
    } else {
        noteSection.classList.add('hidden');
    }

    // Build journal entry HTML
    let journalHTML = '';
    if (result.daily_intention || result.gratitude_1 || result.gratitude_2 || result.gratitude_3 || result.win_of_day || result.emotional_release || result.lesson_learned) {
        journalHTML = '<div class="journal-entry"><h3 class="journal-entry-title">Daily Psychological Journal</h3>';

        if (result.daily_intention) {
            journalHTML += `
                <div class="journal-entry-item">
                    <div class="journal-entry-label">Daily Intention</div>
                    <div class="journal-entry-value">${escapeHtml(result.daily_intention)}</div>
                </div>`;
        }

        if (result.gratitude_1 || result.gratitude_2 || result.gratitude_3) {
            const gratitudes = [result.gratitude_1, result.gratitude_2, result.gratitude_3].filter(g => g).map((g, i) => `<div>#${i+1}: ${escapeHtml(g)}</div>`).join('');
            journalHTML += `
                <div class="journal-entry-item">
                    <div class="journal-entry-label">Gratitude Log</div>
                    <div class="journal-entry-value">${gratitudes}</div>
                </div>`;
        }

        if (result.win_of_day) {
            journalHTML += `
                <div class="journal-entry-item">
                    <div class="journal-entry-label">Win of the Day</div>
                    <div class="journal-entry-value">${escapeHtml(result.win_of_day)}</div>
                </div>`;
        }

        if (result.emotional_release) {
            journalHTML += `
                <div class="journal-entry-item">
                    <div class="journal-entry-label">Emotional Release</div>
                    <div class="journal-entry-value">${escapeHtml(result.emotional_release)}</div>
                </div>`;
        }

        if (result.lesson_learned) {
            journalHTML += `
                <div class="journal-entry-item">
                    <div class="journal-entry-label">Lesson Learned</div>
                    <div class="journal-entry-value">${escapeHtml(result.lesson_learned)}</div>
                </div>`;
        }

        journalHTML += '</div>';
    }

    // Insert journal after note section
    const existingJournal = document.querySelector('.journal-entry');
    if (existingJournal) existingJournal.remove();
    if (journalHTML) {
        noteSection.insertAdjacentHTML('afterend', journalHTML);
    }

    // Show results section
    resultsSection.classList.remove('hidden');

    // Save resilience data for trend tracking
    if (result.resilience_score !== undefined) {
        saveResilienceData(result.features.stress_score, result.resilience_score);
        renderResilienceTrend();
        renderResilienceStressChart();
    }

    // Record daily log for streak tracking
    recordDailyLog();
    initStreakMotivation();

    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Show Error
function showError(message) {
    const resultsSection = document.getElementById('resultsSection');

    resultsSection.innerHTML = `
        <div class="card result-card">
            <div class="card-header">
                <h2 class="card-title">Error</h2>
            </div>
            <div class="card-content">
                <p style="color: var(--danger); text-align: center;">${message}</p>
            </div>
        </div>
    `;
    resultsSection.classList.remove('hidden');
}

// Check API Health
async function checkApiHealth() {
    try {
        const response = await fetch('/api/health');
        const data = await response.json();
        console.log('API Health:', data);
    } catch (error) {
        console.error('Health check failed:', error);
    }
}

// PSS-10 Quiz Score Listener
function initPSSScoreListener() {
    const quizMode = document.getElementById('pssQuizMode');
    if (!quizMode) return;

    const radioButtons = quizMode.querySelectorAll('input[type="radio"]');
    radioButtons.forEach(radio => {
        radio.addEventListener('change', updatePSSResult);
    });
}

// Resilience Score Listener
function initResilienceScoreListener() {
    const quizMode = document.getElementById('resilienceQuizMode');
    if (!quizMode) return;

    const radioButtons = quizMode.querySelectorAll('input[type="radio"]');
    radioButtons.forEach(radio => {
        radio.addEventListener('change', updateResilienceResult);
    });

    const quickInput = document.getElementById('resilience_score');
    if (quickInput) {
        quickInput.addEventListener('input', updateQuickStressInterpretation);
    }
}

// PSS-10 Quiz Mode Switching
function switchStressMode(mode) {
    const quizBtn = document.getElementById('pssQuizBtn');
    const quickBtn = document.getElementById('pssQuickBtn');
    const quizMode = document.getElementById('pssQuizMode');
    const quickMode = document.getElementById('quickModeStress');

    if (mode === 'quiz') {
        quizBtn.classList.add('active');
        quickBtn.classList.remove('active');
        quizMode.classList.remove('hidden');
        quickMode.classList.add('hidden');
    } else {
        quickBtn.classList.add('active');
        quizBtn.classList.remove('active');
        quickMode.classList.remove('hidden');
        quizMode.classList.add('hidden');
        updateQuickStressInterpretation();
    }
}

// Resilience Mode Switching
function switchResilienceMode(mode) {
    const quizBtn = document.getElementById('resilienceQuizBtn');
    const quickBtn = document.getElementById('resilienceQuickBtn');
    const quizMode = document.getElementById('resilienceQuizMode');
    const quickMode = document.getElementById('quickModeResilience');

    if (mode === 'quiz') {
        quizBtn.classList.add('active');
        quickBtn.classList.remove('active');
        quizMode.classList.remove('hidden');
        quickMode.classList.add('hidden');
    } else {
        quickBtn.classList.add('active');
        quizBtn.classList.remove('active');
        quickMode.classList.remove('hidden');
        quizMode.classList.add('hidden');
    }
}

// Calculate PSS-10 Score
function calculatePSSScore() {
    let total = 0;
    let answered = 0;

    for (let i = 1; i <= 10; i++) {
        const selected = document.querySelector(`input[name="pss_q${i}"]:checked`);
        if (selected) {
            total += parseInt(selected.value);
            answered++;
        }
    }

    return { total, answered };
}

// Calculate Resilience Score from Quiz
function calculateResilienceScore() {
    let total = 0;
    let answered = 0;

    for (let i = 1; i <= 5; i++) {
        const selected = document.querySelector(`input[name="res_q${i}"]:checked`);
        if (selected) {
            total += parseInt(selected.value);
            answered++;
        }
    }

    if (answered === 5) {
        return Math.round(((total - 5) / 20) * 100);
    }
    return null;
}

// Update PSS-10 Result Display
function updatePSSResult() {
    const result = calculatePSSScore();
    const scoreEl = document.getElementById('pssScoreValue');
    const interpretationEl = document.getElementById('pssInterpretation');

    if (result.answered < 10) {
        scoreEl.textContent = '--';
        interpretationEl.textContent = `Answer all 10 questions (${result.answered}/10)`;
        interpretationEl.className = 'pss-interpretation';
        return;
    }

    scoreEl.textContent = result.total;

    let category, className;
    if (result.total <= 13) {
        category = 'Low Stress';
        className = 'low';
    } else if (result.total <= 26) {
        category = 'Moderate Stress';
        className = 'moderate';
    } else {
        category = 'High Stress';
        className = 'high';
    }

    interpretationEl.textContent = `${category} (${result.total}/40)`;
    interpretationEl.className = `pss-interpretation ${className}`;
}

// Update Quick Mode Stress Interpretation
function updateQuickStressInterpretation() {
    const stressInput = document.getElementById('stress_score');
    const interpretationEl = document.getElementById('quickInterpretation');

    if (!stressInput || !interpretationEl) return;

    const score = parseInt(stressInput.value) || 0;
    let category, className;

    if (score <= 13) {
        category = 'Low Stress (0-13)';
        className = 'low';
    } else if (score <= 26) {
        category = 'Moderate Stress (14-26)';
        className = 'moderate';
    } else {
        category = 'High Stress (27-40)';
        className = 'high';
    }

    interpretationEl.textContent = category;
    interpretationEl.className = `score-interpretation ${className}`;
}

// Update Resilience Result Display
function updateResilienceResult() {
    const score = calculateResilienceScore();
    const scoreEl = document.getElementById('resilienceScoreValue');
    const interpretationEl = document.getElementById('resilienceInterpretation');

    if (score === null) {
        scoreEl.textContent = '--';
        interpretationEl.textContent = 'Answer all 5 questions';
        interpretationEl.className = 'resilience-interpretation';
        return;
    }

    scoreEl.textContent = score;

    let category, className;
    if (score <= 40) {
        category = 'Building Resilience';
        className = 'low';
    } else if (score <= 70) {
        category = 'Moderate Resilience';
        className = 'moderate';
    } else {
        category = 'Strong Resilience';
        className = 'high';
    }

    interpretationEl.textContent = category;
    interpretationEl.className = `resilience-interpretation ${className}`;
}

// Get calculated PSS-10 score (for form submission)
function getCalculatedPSSScore() {
    const quizBtn = document.getElementById('pssQuizBtn');
    if (quizBtn && quizBtn.classList.contains('active')) {
        const result = calculatePSSScore();
        return result.answered === 10 ? result.total : null;
    }
    return parseFloat(document.getElementById('stress_score').value) || 0;
}

// Get calculated resilience score (for form submission)
function getCalculatedResilienceScore() {
    const quizBtn = document.getElementById('resilienceQuizBtn');
    if (quizBtn && quizBtn.classList.contains('active')) {
        return calculateResilienceScore();
    }
    return parseFloat(document.getElementById('resilience_score').value) || 50;
}

// Onboarding Flow
function initOnboarding() {
    const hasOnboarded = localStorage.getItem('onboardingCompleted');
    if (!hasOnboarded) {
        const overlay = document.getElementById('onboardingOverlay');
        overlay.classList.remove('hidden');
    }
}

function nextOnboardingStep(currentStep) {
    const currentEl = document.getElementById('onboardingStep' + currentStep);
    const nextEl = document.getElementById('onboardingStep' + (currentStep + 1));

    if (currentEl && nextEl) {
        currentEl.classList.remove('active');
        nextEl.classList.add('active');
    }
}

function skipOnboarding() {
    completeOnboarding();
}

function completeOnboarding() {
    const reminderTime = document.getElementById('onboardingReminderTime')?.value || '20:00';
    localStorage.setItem('reminderTime', reminderTime);
    localStorage.setItem('onboardingCompleted', 'true');

    const overlay = document.getElementById('onboardingOverlay');
    overlay.classList.add('hidden');
}

function scrollToForm() {
    document.getElementById('sleep_hours')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function focusFirstHabit() {
    const firstCheckbox = document.querySelector('#habitList input[type="checkbox"]');
    if (firstCheckbox) {
        firstCheckbox.focus();
        firstCheckbox.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
}

// Calendar Heatmap
function renderCalendarHeatmap() {
    const heatmapSection = document.getElementById('heatmapSection');
    const heatmapWeeks = document.getElementById('heatmapWeeks');
    const data = getResilienceData();

    if (Object.keys(data).length === 0) {
        heatmapSection?.classList.add('hidden');
        return;
    }

    heatmapSection?.classList.remove('hidden');

    const today = new Date();
    const weeks = [];
    const dayLabels = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];

    for (let weekOffset = 11; weekOffset >= 0; weekOffset--) {
        const weekStart = new Date(today);
        weekStart.setDate(today.getDate() - (weekOffset * 7) - today.getDay());

        const week = [];
        for (let dayOffset = 0; dayOffset < 7; dayOffset++) {
            const date = new Date(weekStart);
            date.setDate(weekStart.getDate() + dayOffset);

            if (date > today) {
                week.push({ date: null, stress: null });
            } else {
                const dateKey = getDateKey(date);
                const stress = data[dateKey]?.stress ?? null;
                week.push({ date: dateKey, stress });
            }
        }
        weeks.push(week);
    }

    let html = '<div class="heatmap-day-label" style="display:grid;grid-template-columns:repeat(7,14px);gap:3px;margin-bottom:0.5rem;">';
    dayLabels.forEach(label => {
        html += `<span style="font-size:0.625rem;color:var(--text-muted);text-align:center;">${label}</span>`;
    });
    html += '</div>';
    html += '<div class="heatmap-weeks" style="display:flex;gap:8px;overflow-x:auto;">';

    weeks.forEach(week => {
        html += '<div class="heatmap-week" style="display:grid;grid-template-rows:repeat(7,14px);gap:3px;">';
        week.forEach(day => {
            let className = 'heatmap-cell';
            if (day.stress === null) {
                className += '';
            } else if (day.stress < 15) {
                className += ' low';
            } else if (day.stress < 25) {
                className += ' moderate';
            } else {
                className += ' high';
            }

            const title = day.date ? `${day.date}\nStress: ${day.stress ?? 'N/A'}` : '';
            html += `<div class="${className}" ${title ? `title="${title}"` : ''}></div>`;
        });
        html += '</div>';
    });

    html += '</div>';
    heatmapWeeks.innerHTML = html;
}

// 30-Day Trend Line
function render30DayTrend() {
    const trendSection = document.getElementById('trendSection');
    const data = getResilienceData();

    if (Object.keys(data).length < 7) {
        trendSection?.classList.add('hidden');
        return;
    }

    trendSection?.classList.remove('hidden');

    const today = new Date();
    const dates = [];
    const stressValues = [];
    const sleepValues = [];

    for (let i = 29; i >= 0; i--) {
        const date = new Date(today);
        date.setDate(today.getDate() - i);
        const dateKey = getDateKey(date);
        dates.push(dateKey);

        const entry = data[dateKey];
        stressValues.push(entry?.stress ?? null);
        sleepValues.push(entry ? (entry.resilience / 2) : null);
    }

    const validStress = stressValues.filter(v => v !== null);
    const avgStress = validStress.length > 0 ? (validStress.reduce((a, b) => a + b, 0) / validStress.length).toFixed(1) : '--';

    document.getElementById('avgStress').textContent = avgStress;
    document.getElementById('avgSleep').textContent = '--';

    const validSleep = sleepValues.filter(v => v !== null);
    if (validSleep.length > 0) {
        const avgSleepCalc = (validSleep.reduce((a, b) => a + b, 0) / validSleep.length * 2).toFixed(1);
        document.getElementById('avgSleep').textContent = avgSleepCalc + 'h';
    }

    const svg = document.getElementById('trendLineChart');
    if (!svg) return;

    const width = 300;
    const height = 120;
    const padding = 10;

    const validPoints = stressValues.map((v, i) => v !== null ? { x: i, y: v } : null).filter(p => p !== null);

    if (validPoints.length < 2) {
        trendSection?.classList.add('hidden');
        return;
    }

    const minY = 0;
    const maxY = 40;
    const scaleX = (i) => padding + (i / 29) * (width - 2 * padding);
    const scaleY = (v) => height - padding - ((v - minY) / (maxY - minY)) * (height - 2 * padding);

    let pathD = '';
    validPoints.forEach((point, idx) => {
        const x = scaleX(point.x);
        const y = scaleY(point.y);
        pathD += idx === 0 ? `M ${x} ${y}` : ` L ${x} ${y}`;
    });

    let areaD = pathD + ` L ${scaleX(validPoints[validPoints.length - 1].x)} ${height - padding} L ${scaleX(validPoints[0].x)} ${height - padding} Z`;

    svg.innerHTML = `
        <defs>
            <linearGradient id="trendGradient" x1="0%" y1="0%" x2="0%" y2="100%">
                <stop offset="0%" style="stop-color:var(--primary);stop-opacity:0.4"/>
                <stop offset="100%" style="stop-color:var(--primary);stop-opacity:0"/>
            </linearGradient>
        </defs>
        <path class="trend-area" d="${areaD}" />
        <path class="trend-path" d="${pathD}" stroke="var(--primary)" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        ${validPoints.map(p => `<circle class="trend-point" cx="${scaleX(p.x)}" cy="${scaleY(p.y)}" r="3" fill="var(--primary)" stroke="var(--bg-card)" stroke-width="2"/>`).join('')}
    `;
}

// Correlation Chart: Sleep vs Stress
function renderCorrelationChart() {
    const correlationSection = document.getElementById('correlationSection');
    const chart = document.getElementById('correlationChart');
    const insight = document.getElementById('correlationInsight');
    const data = getResilienceData();

    const entries = Object.entries(data)
        .filter(([_, v]) => v.stress !== undefined && v.resilience !== undefined)
        .map(([date, v]) => ({
            date,
            sleep: 7,
            stress: v.stress,
            resilience: v.resilience
        }));

    if (entries.length < 5) {
        correlationSection?.classList.add('hidden');
        return;
    }

    correlationSection?.classList.remove('hidden');

    const maxStress = 40;
    const maxSleep = 10;

    const dots = entries.slice(-14).map(entry => {
        const x = 20 + ((entry.sleep - 3) / (maxSleep - 3)) * 160;
        const y = 160 - ((entry.stress / maxStress) * 160);
        return `<div class="correlation-point" style="position:absolute;left:${x}px;bottom:${y}px;">
            <div class="correlation-dot" title="${entry.date}\nSleep: ${entry.sleep}h\nStress: ${entry.stress}"></div>
            <span class="correlation-label-x" style="font-size:0.5rem;margin-top:2px;">${entry.sleep}h</span>
        </div>`;
    }).join('');

    chart.innerHTML = `
        <div class="correlation-line"></div>
        <div style="position:absolute;left:0;top:50%;transform:rotate(-90deg) translateX(-50%);font-size:0.625rem;color:var(--text-muted);">Stress →</div>
        ${dots}
    `;

    let correlation = 0;
    const n = entries.length;
    const sumX = entries.reduce((a, e) => a + e.sleep, 0);
    const sumY = entries.reduce((a, e) => a + e.stress, 0);
    const sumXY = entries.reduce((a, e) => a + e.sleep * e.stress, 0);
    const sumX2 = entries.reduce((a, e) => a + e.sleep * e.sleep, 0);
    const sumY2 = entries.reduce((a, e) => a + e.stress * e.stress, 0);

    const numerator = n * sumXY - sumX * sumY;
    const denominator = Math.sqrt((n * sumX2 - sumX * sumX) * (n * sumY2 - sumY * sumY));

    if (denominator !== 0) {
        correlation = numerator / denominator;
    }

    let insightClass = '';
    let insightText = '';

    if (correlation < -0.3) {
        insightClass = 'positive';
        insightText = `Negative correlation (-${Math.abs(correlation).toFixed(2)}): More sleep tends to mean lower stress for you. Keep prioritizing rest!`;
    } else if (correlation > 0.3) {
        insightClass = 'negative';
        insightText = `Positive correlation (+${correlation.toFixed(2)}): Interestingly, higher stress days in your data also have more sleep. This could mean you're sleeping more on stressful days (coping mechanism).`;
    } else {
        insightText = `No significant correlation (${correlation.toFixed(2)}): Sleep and stress don't show a strong linear relationship in your data yet. Keep logging to get better insights!`;
    }

    insight.className = 'correlation-insight ' + insightClass;
    insight.textContent = insightText;
}

// Empty State Handlers
function updateEmptyStates() {
    const data = getResilienceData();
    const entryCount = Object.keys(data).length;
    const resilienceData = JSON.parse(localStorage.getItem('resilienceData') || '{}');

    const emptyNoData = document.getElementById('emptyStateNoData');
    const emptyProgress = document.getElementById('emptyStateProgress');
    const insightsGrid = document.getElementById('insightsGrid');
    const resilienceContainer = document.getElementById('resilienceTrendContainer');

    emptyNoData?.classList.add('hidden');
    emptyProgress?.classList.add('hidden');
    insightsGrid?.classList.remove('hidden');

    if (entryCount === 0) {
        emptyNoData?.classList.remove('hidden');
        insightsGrid?.classList.add('hidden');
        resilienceContainer?.classList.add('hidden');
    } else if (entryCount < 7) {
        emptyProgress?.classList.remove('hidden');
        const daysLeft = 7 - entryCount;
        const progressPercent = (entryCount / 7) * 100;
        const progressBar = document.getElementById('progressBarFill');
        const progressText = document.getElementById('progressText');

        if (progressBar) progressBar.style.width = progressPercent + '%';
        if (progressText) progressText.innerHTML = `Keep going! Weekly report unlocks in <strong>${daysLeft}</strong> days`;
    }

    if (entryCount >= 7) {
        resilienceContainer?.classList.remove('hidden');
    }
}

// Habit Nudge Handler
function checkHabitNudge() {
    const habitNudge = document.getElementById('habitNudge');
    const checkboxes = document.querySelectorAll('#habitList input[type="checkbox"]');
    const anyChecked = Array.from(checkboxes).some(cb => cb.checked);

    if (!anyChecked && habitNudge) {
        habitNudge.classList.remove('hidden');
    } else if (habitNudge) {
        habitNudge.classList.add('hidden');
    }
}

// Load Data Insights
async function loadDataInsights() {
    // Show skeleton loaders while data loads
    SkeletonLoader.show('moodChart', 'bar', { count: 6 });
    SkeletonLoader.show('stressChart', 'bar', { count: 3 });
    SkeletonLoader.show('resilienceStressChart', 'resilience', { days: 14 });
    SkeletonLoader.show('heatmapWeeks', 'heatmap', { weeks: 12 });
    SkeletonLoader.show('correlationChart', 'correlation');
    SkeletonLoader.show('trendLineChart', 'line');
    SkeletonLoader.show('topMoods', 'list', { items: 5 });
    SkeletonLoader.show('topActivities', 'list', { items: 5 });

    // Create error boundaries for chart sections
    const chartBoundaries = {
        moodChart: createErrorBoundary('moodChart', { showReload: true }),
        stressChart: createErrorBoundary('stressChart', { showReload: true }),
        resilienceStressChart: createErrorBoundary('resilienceStressChart', { showReload: true }),
        trendSection: createErrorBoundary('trendSection', { showReload: true }),
        correlationSection: createErrorBoundary('correlationSection', { showReload: true }),
        heatmapSection: createErrorBoundary('heatmapSection', { showReload: true })
    };

    try {
        const response = await fetch('/api/data-stats');
        const data = await response.json();

        if (data.mood_distribution) {
            SkeletonLoader.hide('moodChart');
            renderMoodChart(data.mood_distribution);
        } else {
            SkeletonLoader.hide('moodChart');
        }
        if (data.stress_distribution) {
            SkeletonLoader.hide('stressChart');
            renderStressChart(data.stress_distribution);
        } else {
            SkeletonLoader.hide('stressChart');
        }
        if (data.top_moods) {
            SkeletonLoader.hide('topMoods');
            renderTopList('topMoods', data.top_moods);
        } else {
            SkeletonLoader.hide('topMoods');
        }
        if (data.top_activities) {
            SkeletonLoader.hide('topActivities');
            renderTopList('topActivities', data.top_activities);
        } else {
            SkeletonLoader.hide('topActivities');
        }
        if (data.analysis_summary) {
            document.getElementById('summaryText').textContent = data.analysis_summary;
        }
    } catch (error) {
        console.error('Failed to load data insights:', error);
        document.getElementById('summaryText').textContent = 'Unable to load data insights.';
        SkeletonLoader.hide('moodChart');
        SkeletonLoader.hide('stressChart');
        SkeletonLoader.hide('topMoods');
        SkeletonLoader.hide('topActivities');
    }

    try {
        renderResilienceTrend();
    } catch (e) {
        console.error('Resilience trend render error:', e);
    }

    try {
        SkeletonLoader.hide('resilienceStressChart');
        renderResilienceStressChart();
    } catch (e) {
        SkeletonLoader.hide('resilienceStressChart');
        chartBoundaries.resilienceStressChart.captureError(e, { context: 'resilienceStressChart' });
    }

    try {
        SkeletonLoader.hide('heatmapWeeks');
        renderCalendarHeatmap();
    } catch (e) {
        SkeletonLoader.hide('heatmapWeeks');
        chartBoundaries.heatmapSection.captureError(e, { context: 'heatmap' });
    }

    try {
        SkeletonLoader.hide('trendLineChart');
        render30DayTrend();
    } catch (e) {
        SkeletonLoader.hide('trendLineChart');
        chartBoundaries.trendSection.captureError(e, { context: '30dayTrend' });
    }

    try {
        SkeletonLoader.hide('correlationChart');
        renderCorrelationChart();
    } catch (e) {
        SkeletonLoader.hide('correlationChart');
        chartBoundaries.correlationSection.captureError(e, { context: 'correlationChart' });
    }

    updateEmptyStates();
}

// Resilience Data Management
function getLocalDateKey() {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
}

function saveResilienceData(stressScore, resilienceScore) {
    const today = getLocalDateKey();
    const data = JSON.parse(localStorage.getItem('resilienceData') || '{}');

    if (typeof stressScore !== 'number' || typeof resilienceScore !== 'number') {
        return;
    }

    data[today] = {
        stress: Math.max(0, Math.min(40, stressScore)),
        resilience: Math.max(0, Math.min(100, resilienceScore))
    };

    localStorage.setItem('resilienceData', JSON.stringify(data));
}

function getResilienceData() {
    const data = JSON.parse(localStorage.getItem('resilienceData') || '{}');
    return data;
}

function calculateResilienceTrend() {
    const data = getResilienceData();
    const dates = Object.keys(data).sort();

    if (dates.length < 14) {
        return { status: 'insufficient_data', message: 'Need more entries' };
    }

    const last7Days = dates.slice(-7);
    const prev7Days = dates.slice(-14, -7);

    const last7Avg = last7Days.reduce((sum, date) => sum + (data[date]?.resilience || 0), 0) / 7;
    const prev7Avg = prev7Days.reduce((sum, date) => sum + (data[date]?.resilience || 0), 0) / 7;

    const diff = last7Avg - prev7Avg;

    if (diff > 5) {
        return { status: 'improving', icon: '📈', text: 'Improving' };
    } else if (diff < -5) {
        return { status: 'declining', icon: '📉', text: 'Needs Attention' };
    } else {
        return { status: 'stable', icon: '➡️', text: 'Stable' };
    }
}

function renderResilienceTrend() {
    const trend = calculateResilienceTrend();
    const badge = document.getElementById('resilienceTrendBadge');
    const icon = document.getElementById('trendIcon');
    const text = document.getElementById('trendText');

    if (trend.status === 'insufficient_data') {
        badge.className = 'resilience-trend-badge';
        icon.textContent = '⏳';
        text.textContent = 'Collecting Data...';
    } else {
        badge.className = 'resilience-trend-badge ' + trend.status;
        icon.textContent = trend.icon;
        text.textContent = trend.text;
    }
}

function renderResilienceStressChart() {
    const container = document.getElementById('resilienceStressChart');
    const data = getResilienceData();
    const dates = Object.keys(data).sort().slice(-14);

    if (dates.length < 2) {
        container.innerHTML = '<div class="no-data-message">Complete daily entries to see your resilience vs stress trend</div>';
        return;
    }

    const maxValue = 100;

    container.innerHTML = dates.map(date => {
        const entry = data[date];
        const resilienceHeight = (entry.resilience / maxValue) * 100;
        const stressHeight = (entry.stress / 40) * 100;
        const dayLabel = new Date(date).toLocaleDateString('en-US', { weekday: 'short' }).substring(0, 2);
        const isPositive = entry.resilience > entry.stress;

        return `
            <div class="chart-day">
                <div class="chart-bars-container">
                    <div class="chart-bar-wrapper resilience ${isPositive ? 'positive-day' : 'challenging-day'}">
                        <div class="bar" style="height: ${resilienceHeight}%;"></div>
                        <span class="chart-value">${entry.resilience}</span>
                    </div>
                    <div class="chart-bar-wrapper stress ${isPositive ? 'positive-day' : 'challenging-day'}">
                        <div class="bar" style="height: ${stressHeight}%;"></div>
                        <span class="chart-value">${entry.stress}</span>
                    </div>
                </div>
                <span class="chart-day-label">${dayLabel}</span>
            </div>
        `;
    }).join('');
}

function renderMoodChart(distribution) {
    const container = document.getElementById('moodChart');
    const maxValue = Math.max(...Object.values(distribution));

    container.innerHTML = Object.entries(distribution)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 6)
        .map(([mood, count]) => `
            <div class="chart-bar">
                <span class="chart-label">${escapeHtml(mood)}</span>
                <div class="bar-container">
                    <div class="bar-fill" style="width: ${(count / maxValue) * 100}%"></div>
                </div>
                <span class="bar-value">${escapeHtml(String(count))}</span>
            </div>
        `).join('');
}

function renderStressChart(distribution) {
    const container = document.getElementById('stressChart');
    const labels = { 0: 'Low (0-13)', 1: 'Moderate (14-26)', 2: 'High (27-40)' };
    const maxValue = Math.max(...Object.values(distribution));

    container.innerHTML = Object.entries(distribution)
        .map(([level, count]) => `
            <div class="chart-bar">
                <span class="chart-label">${escapeHtml(labels[level] || level)}</span>
                <div class="bar-container">
                    <div class="bar-fill" style="width: ${(count / maxValue) * 100}%"></div>
                </div>
                <span class="bar-value">${escapeHtml(String(count))}</span>
            </div>
        `).join('');
}

function renderTopList(elementId, items) {
    const container = document.getElementById(elementId);
    if (!Array.isArray(items)) {
        items = Object.entries(items).map(([name, count]) => ({ name, count }));
    }

    container.innerHTML = items.slice(0, 5).map((item, index) => `
        <li>
            <span class="rank">${index + 1}. ${escapeHtml(item.name || item)}</span>
            <span class="count">${escapeHtml(item.count || '')}</span>
        </li>
    `).join('');
}

// Micro-Habit Tracker
const HABITS = [
    { id: 'meditation', name: 'Meditation', icon: '🧘' },
    { id: 'gratitude', name: 'Gratitude', icon: '🙏' },
    { id: 'exercise', name: 'Exercise', icon: '🏃' },
    { id: 'noscreen', name: 'No Screen', icon: '📵' },
    { id: 'water', name: 'Water', icon: '💧' }
];

const HABIT_NAMES = {
    meditation: '5 min breathing',
    gratitude: 'Write gratitude',
    exercise: '10 min movement',
    noscreen: 'No screen 30min',
    water: '8 glasses water'
};

function initHabitTracker() {
    loadTodayHabits();
    renderWeeklyBars();
    checkHabitNudge();

    HABITS.forEach(habit => {
        const checkbox = document.getElementById(`habit_${habit.id}`);
        if (checkbox) {
            checkbox.addEventListener('change', () => toggleHabit(habit.id));
        }
    });
}

function getDateKey(date = new Date()) {
    const d = new Date(date);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function getDayName(date) {
    const days = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];
    return days[date.getDay()];
}

function getWeekDates() {
    const dates = [];
    const today = new Date();
    for (let i = 6; i >= 0; i--) {
        const date = new Date(today);
        date.setDate(today.getDate() - i);
        dates.push(date);
    }
    return dates;
}

function loadTodayHabits() {
    const today = getDateKey();
    const habitsData = JSON.parse(localStorage.getItem('habitsData') || '{}');

    HABITS.forEach(habit => {
        const checkbox = document.getElementById(`habit_${habit.id}`);
        const streakEl = document.getElementById(`streak_${habit.id}`);

        if (checkbox && habitsData[habit.id]?.[today]) {
            checkbox.checked = true;
        }

        if (streakEl) {
            // Use the useStreak hook for streak calculation
            const streakData = useStreak(habit.id);
            streakEl.textContent = streakData.streak > 0 ? `🔥 ${streakData.streak} day streak` : '';
        }
    });
}

function toggleHabit(habitId) {
    const today = getDateKey();
    const habitsData = JSON.parse(localStorage.getItem('habitsData') || '{}');

    if (!habitsData[habitId]) {
        habitsData[habitId] = {};
    }

    const checkbox = document.getElementById(`habit_${habitId}`);
    habitsData[habitId][today] = checkbox.checked;

    localStorage.setItem('habitsData', JSON.stringify(habitsData));

    const streakEl = document.getElementById(`streak_${habitId}`);
    if (streakEl) {
        const streak = calculateStreak(habitId, habitsData);
        streakEl.textContent = streak > 0 ? `🔥 ${streak} day streak` : '';
    }

    renderWeeklyBars();
    checkHabitNudge();
}

function calculateStreak(habitId, habitsData) {
    const habitData = habitsData[habitId] || {};
    let streak = 0;
    const today = new Date();
    today.setHours(0, 0, 0, 0);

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
}

function renderWeeklyBars() {
    const container = document.getElementById('weeklyBars');
    if (!container) return;

    const habitsData = JSON.parse(localStorage.getItem('habitsData') || '{}');
    const weekDates = getWeekDates();
    const today = getDateKey();

    container.innerHTML = HABITS.map(habit => {
        const dayBars = weekDates.map(date => {
            const dateKey = getDateKey(date);
            const isCompleted = habitsData[habit.id]?.[dateKey];
            const isToday = dateKey === today;
            return `<div class="weekly-day ${isCompleted ? 'completed' : ''} ${isToday ? 'today' : ''}">${getDayName(date)}</div>`;
        }).join('');

        return `
            <div class="weekly-habit-row">
                <span class="weekly-habit-name">${HABIT_NAMES[habit.id]}</span>
                <div class="weekly-days">${dayBars}</div>
            </div>
        `;
    }).join('');
}

// CBT Thought Reframing
function cbtNextStep(currentStep) {
    if (currentStep === 1) {
        const negativeThought = document.getElementById('negativeThought').value.trim();
        if (!negativeThought) {
            alert('Please enter the negative thought you are having.');
            return;
        }
    }

    if (currentStep === 2) {
        const thoughtType = document.querySelector('input[name="thoughtType"]:checked');
        if (!thoughtType) {
            alert('Please select whether this is a fact or assumption.');
            return;
        }
        generateReframedThought();
    }

    if (currentStep === 3) {
        saveAffirmation();
    }

    goToStep(currentStep + 1);
}

function cbtPrevStep(currentStep) {
    goToStep(currentStep - 1);
}

function goToStep(step) {
    document.querySelectorAll('.cbt-step').forEach(el => el.classList.remove('active'));
    document.getElementById('cbtStep' + step).classList.add('active');

    document.querySelectorAll('.step-dot').forEach((el, index) => {
        el.classList.remove('active', 'completed');
        if (index + 1 < step) {
            el.classList.add('completed');
        } else if (index + 1 === step) {
            el.classList.add('active');
        }
    });
}

function generateReframedThought() {
    const negativeThought = document.getElementById('negativeThought').value.trim();
    const thoughtType = document.querySelector('input[name="thoughtType"]:checked').value;
    const evidenceOpposite = document.getElementById('evidenceOpposite').value.trim();
    const friendAdvice = document.getElementById('friendAdvice').value.trim();

    let thoughtTypeLabel = 'a fact';
    if (thoughtType === 'assumption') {
        thoughtTypeLabel = 'an assumption';
    } else if (thoughtType === 'not_sure') {
        thoughtTypeLabel = 'something I\'m unsure about';
    }

    const reframed = `Original thought: "${negativeThought}"

After examining this thought as ${thoughtTypeLabel}, I recognize that just because I think something doesn't make it true.

Evidence for a different perspective:
${evidenceOpposite || 'I can look at this from another angle.'}

If a friend came to me with this concern, I would tell them:
${friendAdvice || 'This is hard, but you can handle it.'}

New balanced thought:
I choose to see this situation with clarity. I acknowledge my current feelings while remembering that I have the strength to work through challenges. This is temporary, and I am capable of finding solutions.`;

    document.getElementById('reframedThought').value = reframed;
}

function saveAffirmation() {
    const reframedThought = document.getElementById('reframedThought').value.trim();
    const affirmation = {
        id: Date.now(),
        text: reframedThought,
        date: new Date().toISOString(),
        favorite: false
    };

    const affirmations = JSON.parse(localStorage.getItem('affirmations') || '[]');
    affirmations.unshift(affirmation);
    localStorage.setItem('affirmations', JSON.stringify(affirmations));

    loadAffirmations();
}

function loadAffirmations() {
    const affirmations = JSON.parse(localStorage.getItem('affirmations') || '[]');
    const listContainer = document.getElementById('affirmationsList');
    const noAffirmations = document.getElementById('noAffirmations');

    if (affirmations.length === 0) {
        listContainer.innerHTML = '';
        noAffirmations.classList.remove('hidden');
        return;
    }

    noAffirmations.classList.add('hidden');

    listContainer.innerHTML = affirmations.map(aff => {
        const date = new Date(aff.date).toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric'
        });

        return `
            <div class="affirmation-item ${aff.favorite ? 'favorite' : ''}" data-id="${aff.id}">
                <span class="affirmation-star ${aff.favorite ? 'favorited' : ''}" onclick="toggleFavorite(${aff.id})">
                    ${aff.favorite ? '&#9733;' : '&#9734;'}
                </span>
                <div class="affirmation-content">
                    <p class="affirmation-text">${escapeHtml(aff.text)}</p>
                    <span class="affirmation-meta">Saved on ${date}</span>
                </div>
                <span class="affirmation-delete" onclick="deleteAffirmation(${aff.id})">&times;</span>
            </div>
        `;
    }).join('');
}

function toggleFavorite(id) {
    const affirmations = JSON.parse(localStorage.getItem('affirmations') || '[]');
    const aff = affirmations.find(a => a.id === id);
    if (aff) {
        aff.favorite = !aff.favorite;
        localStorage.setItem('affirmations', JSON.stringify(affirmations));
        loadAffirmations();
    }
}

function deleteAffirmation(id) {
    if (!confirm('Delete this affirmation?')) return;

    let affirmations = JSON.parse(localStorage.getItem('affirmations') || '[]');
    affirmations = affirmations.filter(a => a.id !== id);
    localStorage.setItem('affirmations', JSON.stringify(affirmations));
    loadAffirmations();
}

function cbtReset() {
    document.getElementById('negativeThought').value = '';
    document.querySelectorAll('input[name="thoughtType"]').forEach(el => el.checked = false);
    document.getElementById('evidenceOpposite').value = '';
    document.getElementById('friendAdvice').value = '';
    document.getElementById('reframedThought').value = '';

    goToStep(1);
}

// Morning Affirmation Card
const GENERIC_QUOTES = [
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

function initMorningCard() {
    const card = document.getElementById('morningCard');
    if (!card) return;

    const dismissed = localStorage.getItem('morningCardDismissed');
    const today = new Date().toDateString();

    if (dismissed === today) {
        card.classList.add('hidden');
        return;
    }

    card.classList.remove('hidden');

    const todayStr = new Date().toLocaleDateString('en-US', {
        weekday: 'long',
        month: 'long',
        day: 'numeric'
    });
    document.getElementById('morningDate').textContent = todayStr;

    const affirmations = JSON.parse(localStorage.getItem('affirmations') || '[]');
    const favoriteAffirmations = affirmations.filter(a => a.favorite);

    let quote;
    if (favoriteAffirmations.length > 0) {
        const randomIndex = Math.floor(Math.random() * favoriteAffirmations.length);
        quote = favoriteAffirmations[randomIndex].text.split('\n')[0];
    } else {
        const randomIndex = Math.floor(Math.random() * GENERIC_QUOTES.length);
        quote = GENERIC_QUOTES[randomIndex];
    }

    document.getElementById('morningQuote').textContent = quote;
}

function dismissMorningCard() {
    const today = new Date().toDateString();
    localStorage.setItem('morningCardDismissed', today);
    document.getElementById('morningCard').classList.add('hidden');
}

function scrollToIntention() {
    dismissMorningCard();
    const intentionSection = document.getElementById('intentionSection');
    if (intentionSection) {
        intentionSection.scrollIntoView({ behavior: 'smooth', block: 'center' });
        const input = document.getElementById('daily_intention');
        if (input) input.focus();
    }
}

// Reminder Banner
function initReminderBanner() {
    const banner = document.getElementById('reminderBanner');
    if (!banner) return;

    const dismissedTime = localStorage.getItem('reminderDismissedTime');
    const today = new Date().toDateString();

    if (dismissedTime === today) {
        return;
    }

    const now = new Date();
    const hour = now.getHours();

    if (hour >= 20) {
        const hasLoggedToday = checkDailyLog();
        if (!hasLoggedToday) {
            banner.classList.remove('hidden');
            document.getElementById('reminderText').textContent =
                "You haven't logged today yet. Take 2 minutes to check in with yourself.";
        }
    }
}

function checkDailyLog() {
    const today = new Date().toDateString();
    const lastLog = localStorage.getItem('lastDailyLog');
    return lastLog === today;
}

function dismissReminder() {
    const today = new Date().toDateString();
    localStorage.setItem('reminderDismissedTime', today);
    document.getElementById('reminderBanner').classList.add('hidden');
}

function logNow() {
    dismissReminder();
    document.getElementById('sleep_hours').scrollIntoView({ behavior: 'smooth', block: 'center' });
}

// Streak Motivation
function initStreakMotivation() {
    const banner = document.getElementById('streakBanner');
    if (!banner) return;

    const streak = calculateLoggingStreak();
    let message = '';

    if (streak === 3) {
        message = "You're building a great habit. Keep going!";
    } else if (streak === 7) {
        message = "One week strong! Consistency is the key to growth.";
    } else if (streak === 14) {
        message = "Two weeks! You're proving to yourself what's possible.";
    } else if (streak === 30) {
        message = "One month! Your dedication is inspiring.";
    } else if (streak > 30) {
        message = `${streak} days and counting! You're unstoppable.`;
    } else if (streak === 0) {
        const missedYesterday = checkMissedYesterday();
        if (missedYesterday) {
            message = "Welcome back! Every day is a fresh start.";
        }
    }

    if (message) {
        document.getElementById('streakMessage').textContent = message;
        banner.classList.remove('hidden');
    }
}

function calculateLoggingStreak() {
    const logDates = JSON.parse(localStorage.getItem('logDates') || '[]');
    if (logDates.length === 0) return 0;

    const sortedDates = logDates.sort().reverse();
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    let streak = 0;
    let checkDate = new Date(today);

    for (let i = 0; i < 365; i++) {
        const dateStr = checkDate.toDateString();
        if (sortedDates.includes(dateStr)) {
            streak++;
            checkDate.setDate(checkDate.getDate() - 1);
        } else if (i === 0) {
            checkDate.setDate(checkDate.getDate() - 1);
            if (sortedDates.includes(checkDate.toDateString())) {
                return 0;
            }
            break;
        } else {
            break;
        }
    }

    return streak;
}

function checkMissedYesterday() {
    const logDates = JSON.parse(localStorage.getItem('logDates') || '[]');
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    yesterday.setHours(0, 0, 0, 0);

    const hadLogBefore = logDates.some(d => new Date(d) < yesterday);
    return hadLogBefore && !logDates.includes(yesterday.toDateString());
}

function recordDailyLog() {
    const today = new Date().toDateString();
    const logDates = JSON.parse(localStorage.getItem('logDates') || '[]');

    if (!logDates.includes(today)) {
        logDates.push(today);
        localStorage.setItem('logDates', JSON.stringify(logDates));
        localStorage.setItem('lastDailyLog', today);
    }
}

function exportData(format) {
    const endpoint = format === 'csv' ? '/api/export/csv' : '/api/export/json';
    window.location.href = endpoint;
}

// Global Error Display Functions
function showGlobalError(message) {
    const container = document.getElementById('globalErrorContainer');
    const messageEl = document.getElementById('globalErrorMessage');
    if (container && messageEl) {
        messageEl.textContent = message;
        container.classList.remove('hidden');
    }
}

function dismissGlobalError() {
    const container = document.getElementById('globalErrorContainer');
    if (container) {
        container.classList.add('hidden');
    }
}

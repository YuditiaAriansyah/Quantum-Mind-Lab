/**
 * Quantum Mind - SkeletonLoader Component
 * Skeleton loading placeholders for charts while data loads
 *
 * BEFORE: Empty containers or "Loading..." text during data fetch
 * AFTER: Animated skeleton placeholders matching the expected content shape
 *
 * Usage:
 *   SkeletonLoader.show('chartContainer', 'bar');
 *   // ... fetch data ...
 *   SkeletonLoader.hide('chartContainer');
 *
 *   // Or use the loading manager:
 *   LoadingManager.showGlobal('QML model is analyzing...');
 */

const SkeletonLoader = {
    /**
     * Animation keyframes for skeleton shimmer effect
     */
    _styles: `
        @keyframes skeleton-shimmer {
            0% { background-position: -200% 0; }
            100% { background-position: 200% 0; }
        }
        @keyframes skeleton-pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .skeleton {
            background: linear-gradient(
                90deg,
                #f0f0f0 25%,
                #e0e0e0 50%,
                #f0f0f0 75%
            );
            background-size: 200% 100%;
            animation: skeleton-shimmer 1.5s infinite;
            border-radius: 4px;
        }
        .skeleton-pulse {
            animation: skeleton-pulse 1.5s infinite;
        }
        .skeleton-text {
            height: 1em;
            margin: 0.5rem 0;
        }
        .skeleton-title {
            height: 1.5em;
            width: 60%;
            margin: 0.5rem 0;
        }
        .skeleton-circle {
            border-radius: 50%;
        }
        .skeleton-chart-bar {
            display: flex;
            align-items: flex-end;
            gap: 8px;
            height: 120px;
            padding: 1rem;
        }
        .skeleton-chart-bar .skeleton {
            flex: 1;
            min-width: 20px;
        }
        .skeleton-line-chart {
            height: 120px;
            padding: 1rem;
            position: relative;
        }
        .skeleton-heatmap {
            display: grid;
            grid-template-columns: repeat(7, 14px);
            gap: 3px;
        }
        .skeleton-heatmap .skeleton {
            width: 14px;
            height: 14px;
        }
        .skeleton-list {
            list-style: none;
            padding: 0;
            margin: 0;
        }
        .skeleton-list-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.75rem 0;
            border-bottom: 1px solid #eee;
        }
        .skeleton-badge {
            display: inline-block;
            width: 80px;
            height: 24px;
            border-radius: 12px;
        }
        .skeleton-card {
            background: white;
            border-radius: 8px;
            padding: 1rem;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
        .skeleton-grid {
            display: grid;
            gap: 1rem;
        }
        .skeleton-grid-2 {
            grid-template-columns: repeat(2, 1fr);
        }
        .skeleton-grid-3 {
            grid-template-columns: repeat(3, 1fr);
        }
        .loading-overlay {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(255, 255, 255, 0.8);
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            z-index: 100;
        }
        .loading-spinner {
            width: 40px;
            height: 40px;
            border: 3px solid #e0e0e0;
            border-top-color: #6366F1;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
        }
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        .loading-text {
            margin-top: 0.5rem;
            color: #6B7280;
            font-size: 0.875rem;
        }
    `,

    /**
     * Initialize skeleton loader styles
     */
    init() {
        if (typeof document === 'undefined') return;

        if (!document.getElementById('skeleton-styles')) {
            const styleEl = document.createElement('style');
            styleEl.id = 'skeleton-styles';
            styleEl.textContent = this._styles;
            document.head.appendChild(styleEl);
        }
    },

    /**
     * Show skeleton loader in a container
     * @param {string|HTMLElement} container - Container element or ID
     * @param {string} type - Skeleton type: 'bar', 'line', 'heatmap', 'list', 'card', 'grid'
     * @param {Object} options - Additional options
     */
    show(container, type = 'bar', options = {}) {
        this.init();

        const el = typeof container === 'string'
            ? document.getElementById(container)
            : container;

        if (!el) {
            console.warn(`SkeletonLoader: Container not found`);
            return;
        }

        const prevContent = el.dataset.originalContent;
        if (prevContent) return;

        el.dataset.originalContent = el.innerHTML;

        el.innerHTML = this._getSkeletonHTML(type, options);
        el.classList.add('skeleton-container');
    },

    /**
     * Hide skeleton loader and restore original content
     * @param {string|HTMLElement} container - Container element or ID
     */
    hide(container) {
        const el = typeof container === 'string'
            ? document.getElementById(container)
            : container;

        if (!el) return;

        const prevContent = el.dataset.originalContent;
        if (prevContent) {
            el.innerHTML = prevContent;
            delete el.dataset.originalContent;
        }
        el.classList.remove('skeleton-container');
    },

    /**
     * Get skeleton HTML based on type
     * @param {string} type
     * @param {Object} options
     * @returns {string}
     */
    _getSkeletonHTML(type, options) {
        const configs = {
            bar: {
                count: options.count || 5,
                render: () => {
                    let bars = '';
                    const heights = [40, 70, 55, 85, 60, 75, 45];
                    for (let i = 0; i < configs.bar.count; i++) {
                        bars += `<div class="skeleton" style="height: ${heights[i % heights.length]}%;"></div>`;
                    }
                    return `<div class="skeleton-chart-bar">${bars}</div>`;
                }
            },
            line: {
                render: () => `
                    <div class="skeleton-line-chart">
                        <svg width="100%" height="100%" viewBox="0 0 300 120" preserveAspectRatio="none">
                            <path class="skeleton" d="M0,60 Q75,30 150,60 T300,60" fill="none" stroke="#e0e0e0" stroke-width="2"/>
                        </svg>
                    </div>
                `
            },
            heatmap: {
                weeks: options.weeks || 12,
                render: () => {
                    let cells = '';
                    for (let w = 0; w < configs.heatmap.weeks; w++) {
                        for (let d = 0; d < 7; d++) {
                            cells += `<div class="skeleton skeleton-pulse"></div>`;
                        }
                    }
                    return `<div class="skeleton-heatmap">${cells}</div>`;
                }
            },
            list: {
                items: options.items || 5,
                render: () => {
                    let items = '';
                    for (let i = 0; i < configs.list.items; i++) {
                        items += `
                            <li class="skeleton-list-item">
                                <div>
                                    <div class="skeleton skeleton-text" style="width: ${120 + Math.random() * 80}px;"></div>
                                    <div class="skeleton skeleton-text" style="width: ${60 + Math.random() * 40}px; height: 0.75em;"></div>
                                </div>
                                <div class="skeleton skeleton-badge"></div>
                            </li>
                        `;
                    }
                    return `<ul class="skeleton-list">${items}</ul>`;
                }
            },
            card: {
                render: () => `
                    <div class="skeleton-card">
                        <div class="skeleton skeleton-title"></div>
                        <div class="skeleton skeleton-text"></div>
                        <div class="skeleton skeleton-text"></div>
                        <div class="skeleton skeleton-text" style="width: 80%;"></div>
                    </div>
                `
            },
            grid: {
                cols: options.cols || 2,
                rows: options.rows || 2,
                render: () => {
                    let cards = '';
                    for (let i = 0; i < configs.grid.cols * configs.grid.rows; i++) {
                        cards += `
                            <div class="skeleton-card">
                                <div class="skeleton skeleton-title"></div>
                                <div class="skeleton skeleton-text"></div>
                                <div class="skeleton skeleton-text" style="width: 70%;"></div>
                            </div>
                        `;
                    }
                    return `<div class="skeleton-grid skeleton-grid-${configs.grid.cols}">${cards}</div>`;
                }
            },
            correlation: {
                render: () => `
                    <div style="position: relative; height: 180px; padding: 10px;">
                        <div class="skeleton" style="position: absolute; left: 20px; bottom: 80px; width: 10px; height: 10px; border-radius: 50%;"></div>
                        <div class="skeleton" style="position: absolute; left: 60px; bottom: 100px; width: 10px; height: 10px; border-radius: 50%;"></div>
                        <div class="skeleton" style="position: absolute; left: 100px; bottom: 60px; width: 10px; height: 10px; border-radius: 50%;"></div>
                        <div class="skeleton" style="position: absolute; left: 140px; bottom: 120px; width: 10px; height: 10px; border-radius: 50%;"></div>
                        <div class="skeleton" style="position: absolute; left: 180px; bottom: 40px; width: 10px; height: 10px; border-radius: 50%;"></div>
                        <div style="position: absolute; left: 0; top: 50%; width: 100%; height: 1px; background: #e0e0e0;"></div>
                    </div>
                `
            },
            resilience: {
                days: options.days || 14,
                render: () => {
                    let bars = '';
                    for (let i = 0; i < configs.resilience.days; i++) {
                        const h1 = 30 + Math.random() * 60;
                        const h2 = 20 + Math.random() * 50;
                        bars += `
                            <div class="chart-day">
                                <div class="chart-bars-container">
                                    <div class="chart-bar-wrapper resilience">
                                        <div class="skeleton" style="height: ${h1}%;"></div>
                                    </div>
                                    <div class="chart-bar-wrapper stress">
                                        <div class="skeleton" style="height: ${h2}%;"></div>
                                    </div>
                                </div>
                                <span class="chart-day-label" style="color: transparent;">Mo</span>
                            </div>
                        `;
                    }
                    return `<div class="chart-container" style="display: flex; gap: 4px; align-items: flex-end; height: 150px; padding: 1rem;">${bars}</div>`;
                }
            }
        };

        const config = configs[type] || configs.bar;
        return config.render();
    }
};

/**
 * Loading Manager - Global loading state for QML model processing
 */
const LoadingManager = {
    _overlayId: 'global-loading-overlay',
    _count: 0,

    /**
     * Show global loading overlay
     * @param {string} message - Loading message to display
     */
    showGlobal(message = 'Loading...') {
        this._count++;

        if (document.getElementById(this._overlayId)) {
            const existingMsg = document.querySelector(`#${this._overlayId} .loading-text`);
            if (existingMsg) existingMsg.textContent = message;
            return;
        }

        const overlay = document.createElement('div');
        overlay.id = this._overlayId;
        overlay.innerHTML = `
            <div class="loading-overlay" style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(255,255,255,0.95); z-index: 9999;">
                <div class="loading-spinner"></div>
                <p class="loading-text">${message}</p>
            </div>
        `;

        document.body.appendChild(overlay);
        document.body.style.overflow = 'hidden';
    },

    /**
     * Hide global loading overlay
     * @param {boolean} force - Force hide even if multiple loadings are active
     */
    hideGlobal(force = false) {
        if (!force) {
            this._count = Math.max(0, this._count - 1);
            if (this._count > 0) return;
        }

        this._count = 0;
        const overlay = document.getElementById(this._overlayId);
        if (overlay) {
            overlay.remove();
            document.body.style.overflow = '';
        }
    },

    /**
     * Check if loading is active
     * @returns {boolean}
     */
    isLoading() {
        return this._count > 0;
    }
};

/**
 * QML Model Loading State - Special loading for model inference
 */
const QMLLoadingState = {
    _loading: false,
    _listeners: new Set(),

    /**
     * Set QML model loading state
     * @param {boolean} loading
     * @param {string} message
     */
    setLoading(loading, message = 'QML Model is analyzing...') {
        this._loading = loading;

        if (loading) {
            LoadingManager.showGlobal(message);
        } else {
            LoadingManager.hideGlobal(true);
        }

        this._notifyListeners();
    },

    /**
     * Check if QML model is loading
     * @returns {boolean}
     */
    isLoading() {
        return this._loading;
    },

    /**
     * Add a listener for loading state changes
     * @param {Function} listener
     */
    addListener(listener) {
        this._listeners.add(listener);
    },

    /**
     * Remove a listener
     * @param {Function} listener
     */
    removeListener(listener) {
        this._listeners.delete(listener);
    },

    /**
     * Notify all listeners of state change
     */
    _notifyListeners() {
        this._listeners.forEach(listener => {
            try {
                listener(this._loading);
            } catch (e) {
                console.error('QMLLoadingState listener error:', e);
            }
        });
    }
};

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { SkeletonLoader, LoadingManager, QMLLoadingState };
}

// Export for window
if (typeof window !== 'undefined') {
    window.SkeletonLoader = SkeletonLoader;
    window.LoadingManager = LoadingManager;
    window.QMLLoadingState = QMLLoadingState;
}

export { SkeletonLoader, LoadingManager, QMLLoadingState };
export default { SkeletonLoader, LoadingManager, QMLLoadingState };
/**
 * Quantum Mind - ErrorBoundary Component
 * Catches and displays errors gracefully
 *
 * BEFORE: Uncaught errors crash the entire app, no user-friendly error display
 * AFTER: ErrorBoundary catches errors, displays graceful fallback UI, logs for debugging
 *
 * Usage:
 *   const boundary = new ErrorBoundary('chartSection', document.getElementById('chart'));
 *   try {
 *     riskyOperation();
 *   } catch (error) {
 *     boundary.captureError(error, { context: 'chart rendering' });
 *   }
 */

class ErrorBoundary {
    /**
     * Create an ErrorBoundary instance
     * @param {string} name - Identifier for this boundary (e.g., 'chartSection', 'apiCall')
     * @param {HTMLElement} container - DOM element to show error state in
     * @param {Object} options - Configuration options
     */
    constructor(name, container = null, options = {}) {
        this.name = name;
        this.container = container;
        this.options = {
            showStack: options.showStack || false,
            showReload: options.showReload !== false,
            onError: options.onError || null,
            fallbackUI: options.fallbackUI || null,
            ...options
        };

        this.error = null;
        this.errorInfo = null;
        this.hasError = false;

        if (typeof window !== 'undefined') {
            window.ErrorBoundaries = window.ErrorBoundaries || new Map();
            window.ErrorBoundings = window.ErrorBoundaries;
            window.ErrorBoundaries.set(name, this);
        }
    }

    /**
     * Capture and handle an error
     * @param {Error} error - The error object
     * @param {Object} context - Additional context information
     */
    captureError(error, context = {}) {
        this.error = error;
        this.errorInfo = {
            message: error.message || String(error),
            stack: error.stack || '',
            context,
            timestamp: new Date().toISOString(),
            userAgent: typeof navigator !== 'undefined' ? navigator.userAgent : 'unknown',
            url: typeof window !== 'undefined' ? window.location.href : 'unknown'
        };

        this.hasError = true;

        console.error(`[ErrorBoundary:${this.name}] Error captured:`, {
            error: this.error,
            context: this.errorInfo
        });

        if (this.options.onError) {
            try {
                this.options.onError(this.error, this.errorInfo);
            } catch (callbackError) {
                console.error('[ErrorBoundary] onError callback failed:', callbackError);
            }
        }

        this.renderErrorUI();

        return this;
    }

    /**
     * Wrap a function with error handling
     * @param {Function} fn - Function to wrap
     * @param {Object} context - Context for error reporting
     * @returns {Function} Wrapped function
     */
    wrap(fn, context = {}) {
        return (...args) => {
            try {
                return fn(...args);
            } catch (error) {
                this.captureError(error, { ...context, args: args.map(a => typeof a === 'object' ? '[Object]' : a) });
                return null;
            }
        };
    }

    /**
     * Wrap an async function with error handling
     * @param {Function} fn - Async function to wrap
     * @param {Object} context - Context for error reporting
     * @returns {Function} Wrapped async function
     */
    wrapAsync(fn, context = {}) {
        return async (...args) => {
            try {
                return await fn(...args);
            } catch (error) {
                this.captureError(error, { ...context, args: args.map(a => typeof a === 'object' ? '[Object]' : a) });
                return null;
            }
        };
    }

    /**
     * Render the error UI in the container
     */
    renderErrorUI() {
        if (!this.container) return;

        const errorHTML = this.options.fallbackUI || this._getDefaultErrorUI();
        this.container.innerHTML = errorHTML;

        if (this.options.showReload) {
            const reloadBtn = this.container.querySelector('[data-error-action="reload"]');
            if (reloadBtn) {
                reloadBtn.addEventListener('click', () => this.handleReload());
            }
        }

        const retryBtn = this.container.querySelector('[data-error-action="retry"]');
        if (retryBtn) {
            retryBtn.addEventListener('click', () => this.handleRetry());
        }
    }

    /**
     * Get default error UI HTML
     * @returns {string} HTML string for error display
     */
    _getDefaultErrorUI() {
        const errorMessage = this.error?.message || 'An unexpected error occurred';
        const truncatedMessage = errorMessage.length > 100
            ? errorMessage.substring(0, 100) + '...'
            : errorMessage;

        return `
            <div class="error-boundary" style="
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                padding: 2rem;
                text-align: center;
                background: rgba(239, 68, 68, 0.1);
                border: 1px solid rgba(239, 68, 68, 0.3);
                border-radius: 8px;
                margin: 1rem 0;
            ">
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">⚠️</div>
                <h4 style="
                    color: #EF4444;
                    margin: 0 0 0.5rem 0;
                    font-size: 1rem;
                ">Something went wrong</h4>
                <p style="
                    color: #6B7280;
                    margin: 0 0 1rem 0;
                    font-size: 0.875rem;
                ">${this._escapeHtml(truncatedMessage)}</p>
                ${this.options.showReload ? `
                    <button
                        data-error-action="reload"
                        style="
                            padding: 0.5rem 1rem;
                            background: #EF4444;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            cursor: pointer;
                            font-size: 0.875rem;
                        "
                    >Reload Page</button>
                ` : ''}
            </div>
        `;
    }

    /**
     * Handle reload action
     */
    handleReload() {
        if (typeof window !== 'undefined') {
            window.location.reload();
        }
    }

    /**
     * Handle retry action
     */
    handleRetry() {
        this.clearError();
        const retryEvent = new CustomEvent('errorBoundaryRetry', {
            detail: { name: this.name }
        });
        if (typeof window !== 'undefined') {
            window.dispatchEvent(retryEvent);
        }
    }

    /**
     * Clear the error state
     */
    clearError() {
        this.error = null;
        this.errorInfo = null;
        this.hasError = false;
    }

    /**
     * Check if this boundary has an active error
     * @returns {boolean}
     */
    hasActiveError() {
        return this.hasError;
    }

    /**
     * Get error details for debugging
     * @returns {Object|null}
     */
    getErrorDetails() {
        return this.hasError ? {
            name: this.name,
            error: this.error,
            info: this.errorInfo
        } : null;
    }

    /**
     * Escape HTML to prevent XSS
     * @param {string} text - Text to escape
     * @returns {string}
     */
    _escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

/**
 * Global Error Handler - Catches unhandled errors
 */
class GlobalErrorHandler {
    constructor() {
        this.handlers = new Set();
        this.init();
    }

    init() {
        if (typeof window === 'undefined') return;

        window.addEventListener('error', (event) => {
            this.handleError(event.error || new Error(event.message), {
                type: 'unhandled',
                filename: event.filename,
                lineno: event.lineno,
                colno: event.colno
            });
        });

        window.addEventListener('unhandledrejection', (event) => {
            this.handleError(event.reason || new Error('Unhandled Promise rejection'), {
                type: 'unhandledPromise',
                promise: event.promise
            });
        });
    }

    /**
     * Add an error handler
     * @param {Function} handler - Handler function(error, context)
     */
    addHandler(handler) {
        this.handlers.add(handler);
    }

    /**
     * Remove an error handler
     * @param {Function} handler - Handler to remove
     */
    removeHandler(handler) {
        this.handlers.delete(handler);
    }

    /**
     * Handle an error
     * @param {Error} error - The error
     * @param {Object} context - Context information
     */
    handleError(error, context = {}) {
        const errorData = {
            error,
            context,
            timestamp: new Date().toISOString(),
            url: window.location.href
        };

        console.error('[GlobalErrorHandler] Unhandled error:', errorData);

        this.handlers.forEach(handler => {
            try {
                handler(error, context);
            } catch (handlerError) {
                console.error('[GlobalErrorHandler] Handler failed:', handlerError);
            }
        });
    }
}

// Initialize global error handler
const globalErrorHandler = typeof window !== 'undefined'
    ? new GlobalErrorHandler()
    : null;

/**
 * Create a simple error boundary with a container element
 * @param {string} containerId - ID of the container element
 * @param {Object} options - ErrorBoundary options
 * @returns {ErrorBoundary}
 */
function createErrorBoundary(containerId, options = {}) {
    const container = document.getElementById(containerId);
    return new ErrorBoundary(containerId, container, options);
}

/**
 * Display a toast notification for errors
 * @param {string} message - Error message
 * @param {number} duration - Duration in ms
 */
function showErrorToast(message, duration = 5000) {
    const toast = document.createElement('div');
    toast.className = 'error-toast';
    toast.innerHTML = `
        <span class="error-toast-icon">⚠️</span>
        <span class="error-toast-message">${message}</span>
        <button class="error-toast-close">&times;</button>
    `;

    toast.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        background: #FEE2E2;
        border: 1px solid #EF4444;
        border-radius: 8px;
        padding: 1rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
        z-index: 10000;
        animation: slideIn 0.3s ease-out;
    `;

    document.body.appendChild(toast);

    const closeBtn = toast.querySelector('.error-toast-close');
    closeBtn.addEventListener('click', () => {
        toast.remove();
    });

    if (duration > 0) {
        setTimeout(() => {
            if (toast.parentNode) {
                toast.remove();
            }
        }, duration);
    }
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { ErrorBoundary, GlobalErrorHandler, createErrorBoundary, showErrorToast };
}

// Export for window
if (typeof window !== 'undefined') {
    window.ErrorBoundary = ErrorBoundary;
    window.GlobalErrorHandler = GlobalErrorHandler;
    window.createErrorBoundary = createErrorBoundary;
    window.showErrorToast = showErrorToast;
    window.globalErrorHandler = globalErrorHandler;
}

export { ErrorBoundary, GlobalErrorHandler, createErrorBoundary, showErrorToast };
export default ErrorBoundary;
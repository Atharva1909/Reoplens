function formatDate(date) {
    if (!(date instanceof Date)) date = new Date(date);
    return date.toISOString().split('T')[0];
}

function debounce(fn, delay) {
    let timeoutId;
    return function (...args) {
        clearTimeout(timeoutId);
        timeoutId = setTimeout(() => fn.apply(this, args), delay);
    };
}

function formatCurrency(amount) {
    return `$${Number(amount).toFixed(2)}`;
}

class EventEmitter {
    constructor() {
        this.events = {};
    }
    on(event, listener) {
        if (!this.events[event]) this.events[event] = [];
        this.events[event].push(listener);
    }
    emit(event, ...args) {
        if (this.events[event]) {
            this.events[event].forEach(listener => listener(...args));
        }
    }
    off(event, listenerToRemove) {
        if (this.events[event]) {
            this.events[event] = this.events[event].filter(l => l !== listenerToRemove);
        }
    }
}

export { formatDate, debounce, formatCurrency, EventEmitter };

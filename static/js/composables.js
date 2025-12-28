const useSessions = () => {
    const Vue = window.Vue;
    const ref = Vue.ref;
    const reactive = Vue.reactive;
    const watch = Vue.watch;
    const onMounted = Vue.onMounted;
    const onUnmounted = Vue.onUnmounted;
    const sessions = ref([]);
    const currentSession = ref(null);
    const loading = ref(false);

    const loadSessions = async () => {
        try {
            loading.value = true;
            sessions.value = await sessionApi.getAll();
        } catch (error) {
            console.error('Failed to load sessions:', error);
        } finally {
            loading.value = false;
        }
    };

    const createSession = async (data) => {
        try {
            const result = await sessionApi.create(data);
            await loadSessions();
            return result;
        } catch (error) {
            console.error('Failed to create session:', error);
            throw error;
        }
    };

    const selectSession = async (session) => {
        currentSession.value = session;
    };

    const startTrace = async (sessionId) => {
        try {
            const result = await sessionApi.start(sessionId);
            await loadSessions();
            const updated = sessions.value.find(s => s.id === sessionId);
            if (updated) currentSession.value = updated;
            return result;
        } catch (error) {
            console.error('Failed to start trace:', error);
            throw error;
        }
    };

    const stopTrace = async (sessionId) => {
        try {
            const result = await sessionApi.stop(sessionId);
            await loadSessions();
            const updated = sessions.value.find(s => s.id === sessionId);
            if (updated) currentSession.value = updated;
            return result;
        } catch (error) {
            console.error('Failed to stop trace:', error);
            throw error;
        }
    };

    const deleteSession = async (sessionId) => {
        try {
            await sessionApi.delete(sessionId);
            if (currentSession.value?.id === sessionId) {
                currentSession.value = null;
            }
            await loadSessions();
        } catch (error) {
            console.error('Failed to delete session:', error);
            throw error;
        }
    };

    return {
        sessions,
        currentSession,
        loading,
        loadSessions,
        createSession,
        selectSession,
        startTrace,
        stopTrace,
        deleteSession
    };
};

const useFrames = (sessionId) => {
    const Vue = window.Vue;
    const ref = Vue.ref;
    const watch = Vue.watch;
    const frames = ref([]);
    const loading = ref(false);
    const totalCount = ref(0);

    const loadFrames = async (params = {}) => {
        if (!sessionId.value) return;

        try {
            loading.value = true;
            const result = await framesApi.getBySession(sessionId.value, params);
            frames.value = result.frames || [];
            totalCount.value = result.total || 0;
        } catch (error) {
            console.error('Failed to load frames:', error);
        } finally {
            loading.value = false;
        }
    };

    const searchFrames = async (keyword) => {
        if (!sessionId.value) return;

        try {
            loading.value = true;
            const result = await framesApi.search(sessionId.value, keyword);
            frames.value = result.frames || [];
            totalCount.value = result.total || 0;
        } catch (error) {
            console.error('Failed to search frames:', error);
        } finally {
            loading.value = false;
        }
    };

    const refreshFrames = () => {
        loadFrames();
    };

    watch(sessionId, (newId) => {
        if (newId) {
            loadFrames();
        } else {
            frames.value = [];
            totalCount.value = 0;
        }
    });

    return {
        frames,
        loading,
        totalCount,
        loadFrames,
        searchFrames,
        refreshFrames
    };
};

const useHighlights = (sessionId) => {
    const Vue = window.Vue;
    const ref = Vue.ref;
    const watch = Vue.watch;
    const highlights = ref([]);

    const loadHighlights = async () => {
        if (!sessionId.value) return;

        try {
            highlights.value = await framesApi.getHighlights(sessionId.value);
        } catch (error) {
            console.error('Failed to load highlights:', error);
        }
    };

    const addHighlight = async (frameId, columnName, color, isColumnHighlight = false) => {
        try {
            await framesApi.addHighlight(sessionId.value, frameId, columnName, color, isColumnHighlight);
            await loadHighlights();
        } catch (error) {
            console.error('Failed to add highlight:', error);
            throw error;
        }
    };

    const removeHighlight = async (highlightId) => {
        try {
            await framesApi.removeHighlight(sessionId.value, highlightId);
            await loadHighlights();
        } catch (error) {
            console.error('Failed to remove highlight:', error);
            throw error;
        }
    };

    watch(sessionId, (newId) => {
        if (newId) {
            loadHighlights();
        } else {
            highlights.value = [];
        }
    });

    return {
        highlights,
        loadHighlights,
        addHighlight,
        removeHighlight
    };
};

const usePorts = () => {
    const availablePorts = ref([]);
    const loading = ref(false);

    const loadPorts = async () => {
        try {
            loading.value = true;
            availablePorts.value = await portsApi.getAvailable();
        } catch (error) {
            console.error('Failed to load ports:', error);
        } finally {
            loading.value = false;
        }
    };

    return {
        availablePorts,
        loading,
        loadPorts
    };
};

const useStats = (sessionId) => {
    const Vue = window.Vue;
    const reactive = Vue.reactive;
    const watch = Vue.watch;
    const onUnmounted = Vue.onUnmounted;
    const stats = reactive({
        totalFrames: 0,
        bytesReceived: 0,
        duration: 0,
        modules: 0
    });

    let intervalId = null;

    const loadStats = async () => {
        if (!sessionId.value) return;

        try {
            const data = await sessionApi.getStats(sessionId.value);
            stats.totalFrames = data.total_frames || 0;
            stats.bytesReceived = data.bytes_received || 0;
            stats.duration = data.duration || 0;
            stats.modules = data.modules || 0;
        } catch (error) {
            console.error('Failed to load stats:', error);
        }
    };

    const startAutoRefresh = (interval = 1000) => {
        stopAutoRefresh();
        intervalId = setInterval(loadStats, interval);
    };

    const stopAutoRefresh = () => {
        if (intervalId) {
            clearInterval(intervalId);
            intervalId = null;
        }
    };

    watch(sessionId, (newId) => {
        if (newId) {
            loadStats();
        } else {
            stats.totalFrames = 0;
            stats.bytesReceived = 0;
            stats.duration = 0;
            stats.modules = 0;
        }
    });

    onUnmounted(() => {
        stopAutoRefresh();
    });

    return {
        stats,
        loadStats,
        startAutoRefresh,
        stopAutoRefresh
    };
};

const useUtils = () => {
    const formatDate = (dateString) => {
        if (!dateString) return '';
        const date = new Date(dateString);
        return date.toLocaleString('zh-CN');
    };

    const formatBytes = (bytes) => {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const debounce = (fn, delay) => {
        let timeoutId = null;
        return (...args) => {
            clearTimeout(timeoutId);
            timeoutId = setTimeout(() => fn(...args), delay);
        };
    };

    const showToast = (message, type = 'info') => {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    };

    return {
        formatDate,
        formatBytes,
        debounce,
        showToast
    };
};

window.useSessions = useSessions;
window.useFrames = useFrames;
window.useHighlights = useHighlights;
window.usePorts = usePorts;
window.useStats = useStats;
window.useUtils = useUtils;

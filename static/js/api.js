const API_BASE_URL = '/api';

const apiService = {
    async request(method, url, data = null) {
        const config = {
            method,
            url: `${API_BASE_URL}${url}`,
            headers: {
                'Content-Type': 'application/json'
            }
        };
        
        if (data) {
            config.data = data;
        }
        
        try {
            const response = await axios(config);
            return response.data;
        } catch (error) {
            console.error(`API Error [${method} ${url}]:`, error);
            throw error;
        }
    },

    async get(url) {
        return this.request('GET', url);
    },

    async post(url, data) {
        return this.request('POST', url, data);
    },

    async put(url, data) {
        return this.request('PUT', url, data);
    },

    async delete(url) {
        return this.request('DELETE', url);
    }
};

const sessionApi = {
    async getAll() {
        return apiService.get('/sessions');
    },

    async getById(id) {
        return apiService.get(`/sessions/${id}`);
    },

    async create(data) {
        return apiService.post('/sessions', data);
    },

    async start(id) {
        return apiService.post(`/sessions/${id}/start`);
    },

    async stop(id) {
        return apiService.post(`/sessions/${id}/stop`);
    },

    async delete(id) {
        return apiService.delete(`/sessions/${id}`);
    },

    async getStats(id) {
        return apiService.get(`/sessions/${id}/stats`);
    }
};

const framesApi = {
    async getBySession(sessionId, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        return apiService.get(`/sessions/${sessionId}/frames${queryString ? '?' + queryString : ''}`);
    },

    async search(sessionId, keyword) {
        return apiService.get(`/sessions/${sessionId}/frames?search=${encodeURIComponent(keyword)}`);
    },

    async filter(sessionId, filters) {
        return apiService.get(`/sessions/${sessionId}/frames?filter=${encodeURIComponent(JSON.stringify(filters))}`);
    },

    async addHighlight(sessionId, frameId, columnName, color, isColumnHighlight = false) {
        return apiService.post(`/sessions/${sessionId}/frames/${frameId}/highlight`, {
            column_name: columnName,
            color,
            is_column_highlight: isColumnHighlight
        });
    },

    async getHighlights(sessionId) {
        return apiService.get(`/sessions/${sessionId}/highlights`);
    },

    async removeHighlight(sessionId, highlightId) {
        return apiService.delete(`/sessions/${sessionId}/highlights/${highlightId}`);
    }
};

const portsApi = {
    async getAvailable() {
        return apiService.get('/available-ports');
    }
};

window.apiService = apiService;
window.sessionApi = sessionApi;
window.framesApi = framesApi;
window.portsApi = portsApi;

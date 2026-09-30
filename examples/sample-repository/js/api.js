import { AuthManager } from './auth.js';

class ApiClient {
    constructor(baseUrl) {
        this.baseUrl = baseUrl;
    }

    async _request(endpoint, method, data = null) {
        const headers = { 'Content-Type': 'application/json' };
        const token = localStorage.getItem('auth_token');
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const config = { method, headers };
        if (data) {
            config.body = JSON.stringify(data);
        }

        const response = await fetch(`${this.baseUrl}${endpoint}`, config);
        return await response.json();
    }

    get(endpoint) { return this._request(endpoint, 'GET'); }
    post(endpoint, data) { return this._request(endpoint, 'POST', data); }
    put(endpoint, data) { return this._request(endpoint, 'PUT', data); }
    delete(endpoint) { return this._request(endpoint, 'DELETE'); }
}

function createApiClient(baseUrl) {
    return new ApiClient(baseUrl);
}

export { ApiClient, createApiClient };

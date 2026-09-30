class AuthManager {
    constructor(apiClient) {
        this.apiClient = apiClient;
        this.tokenKey = 'auth_token';
    }
    
    async login(username, password) {
        const response = await this.apiClient.post('/login', { username, password });
        if (response.status === 200 && response.data.token) {
            localStorage.setItem(this.tokenKey, response.data.token);
            return true;
        }
        return false;
    }
    
    logout() {
        localStorage.removeItem(this.tokenKey);
    }
    
    getToken() {
        return localStorage.getItem(this.tokenKey);
    }
    
    isAuthenticated() {
        return !!this.getToken();
    }
}

export { AuthManager };

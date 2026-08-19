import axios from 'axios';

const apiClient = axios.create({
    baseURL: '', // Let Vite proxy handle this
    timeout: 30000,
    headers: {
        'Content-Type': 'application/json'
    }
});

apiClient.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('token');
        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
    },
    (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
    (response) => response.data,
    (error) => {
        let errorMessage = 'Network Error. Please check your connection.';
        if (error.response && error.response.data && error.response.data.message) {
            errorMessage = error.response.data.message;
            if (error.response.data.errors && error.response.data.errors.length > 0) {
                errorMessage += ' (' + JSON.stringify(error.response.data.errors) + ')';
            }
        }
        // Using generic alert here, but can trigger global toast dispatcher if implemented
        console.error('API Error:', errorMessage);
        return Promise.reject(new Error(errorMessage));
    }
);

export default apiClient;

// Note: JWT interceptor added for 401 handling
apiClient.interceptors.response.use(
    res => res,
    async error => {
        if (error.response && error.response.status === 401) {
            console.warn('Unauthorized, redirecting to login...');
            localStorage.removeItem('token');
            window.location.href = '/login';
        }
        return Promise.reject(error);
    }
);

import apiClient from './axiosConfig';

// Auth (reuses the existing mock JWT login: admin/admin123, viewer/viewer123)
export const login = (username, password) => {
    const form = new URLSearchParams();
    form.append('username', username);
    form.append('password', password);
    return apiClient.post('/api/auth/login', form, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
};

// Conversations
export const listConversations = (params = {}) =>
    apiClient.get('/api/wa/conversations', { params });

export const getConversation = (id) =>
    apiClient.get(`/api/wa/conversations/${id}`);

export const getMessages = (id, params = {}) =>
    apiClient.get(`/api/wa/conversations/${id}/messages`, { params });

export const markRead = (id) =>
    apiClient.post(`/api/wa/conversations/${id}/read`, {});

export const setHandover = (id, on) =>
    apiClient.post(`/api/wa/conversations/${id}/handover`, { on });

export const assignConversation = (id, assignee) =>
    apiClient.post(`/api/wa/conversations/${id}/assign`, { assignee });

export const replyToConversation = (id, body) =>
    apiClient.post(`/api/wa/conversations/${id}/reply`, { body });

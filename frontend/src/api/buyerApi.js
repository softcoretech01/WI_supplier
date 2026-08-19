import apiClient from './axiosConfig';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export const getBuyers = (supplierId) => apiClient.get('/api/buyers', { params: { supplier_id: supplierId } });

import apiClient from './axiosConfig';

export const getSuppliers = () => apiClient.get('/api/suppliers');

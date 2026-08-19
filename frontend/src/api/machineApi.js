import apiClient from './axiosConfig';

export const getMachines = () => apiClient.get('/api/machines');
export const getModels = (supplierId) => apiClient.get('/api/models', { params: { supplier_id: supplierId } });

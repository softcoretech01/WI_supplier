import apiClient from './axiosConfig';

export const searchProposals = (filters) => apiClient.post('/api/proposals/search', filters);
export const getProposalDetails = (id) => apiClient.get(`/api/proposals/${id}`);
export const getProposalItems = (id) => apiClient.get(`/api/proposals/${id}/items`);
export const assignBuyers = (id, buyerIds) => apiClient.put(`/api/proposals/${id}/buyers`, { buyer_ids: buyerIds });
export const updateRate = (detailId, rate) => apiClient.put(`/api/proposals/details/${detailId}/rate`, { rate: rate.toString() });
export const moveToWaitingList = (id) => apiClient.put(`/api/proposals/${id}/waiting-list`);
export const getProposalSummary = (id) => apiClient.get(`/api/proposals/${id}/summary`);

export const getProposalHistory = (id) => apiClient.get(`/api/proposals/${id}/history`);
export const downloadProposalPdf = (id) => apiClient.get(`/api/proposals/${id}/pdf?t=${new Date().getTime()}`, { responseType: 'blob' });

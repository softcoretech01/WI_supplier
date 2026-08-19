import apiClient from './axiosConfig';

export const getContactPhone = (buyerId, supplierId) => {
    return apiClient.get('/api/whatsapp/contact-phone', { params: { buyer_id: buyerId, supplier_id: supplierId } });
};

export const sendWhatsAppProposal = (proposalId, buyerId, caption, phoneNumber) => {
    return apiClient.post('/api/whatsapp/send', { proposal_id: proposalId, buyer_id: buyerId, caption, phone_number: phoneNumber });
};

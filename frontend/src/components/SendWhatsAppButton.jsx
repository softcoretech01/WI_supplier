import React, { useState, useEffect } from 'react';
import { Button } from 'primereact/button';
import { Dialog } from 'primereact/dialog';
import { Dropdown } from 'primereact/dropdown';
import { InputTextarea } from 'primereact/inputtextarea';
import { sendWhatsAppProposal, getContactPhone } from '../api/whatsappApi';
import { downloadProposalPdf } from '../api/proposalApi';
import { getBuyers } from '../api/buyerApi';

const SendWhatsAppButton = ({ proposalId, buyerId, supplierId, onSuccess, onError }) => {
    const [loading, setLoading] = useState(false);
    const [visible, setVisible] = useState(false);
    const [phoneNumber, setPhoneNumber] = useState('');
    const [caption, setCaption] = useState('Please review the attached proposal.');
    const [sent, setSent] = useState(false);
    const [pdfBlobUrl, setPdfBlobUrl] = useState(null);
    const [errorMessage, setErrorMessage] = useState('');
    const [buyers, setBuyers] = useState([]);
    const [selectedBuyer, setSelectedBuyer] = useState(null);

    useEffect(() => {
        if (visible && supplierId) {
            getBuyers(supplierId).then(res => {
                if (res && res.data) {
                    const mappedBuyers = res.data.map(b => ({
                        id: b.BuyerId,
                        name: b.bName
                    }));
                    setBuyers(mappedBuyers);
                }
            }).catch(err => console.error("Error fetching buyers", err));
        } else if (!visible) {
            setSelectedBuyer(null);
            setPhoneNumber('');
        }
    }, [visible, supplierId]);

    useEffect(() => {
        if (visible) {
            if (proposalId && !pdfBlobUrl) {
                downloadProposalPdf(proposalId).then(blob => {
                    const url = URL.createObjectURL(blob);
                    setPdfBlobUrl(url);
                }).catch(err => console.error('Failed to load PDF for WhatsApp preview', err));
            }
        }
    }, [visible, proposalId]);

    useEffect(() => {
        if (visible && selectedBuyer) {
            getContactPhone(selectedBuyer.id, supplierId).then(res => {
                if (res && res.data && res.data.phone_number) {
                    setPhoneNumber(res.data.phone_number);
                    setErrorMessage('');
                } else {
                    setPhoneNumber('');
                    setErrorMessage('Selected buyer does not have a valid WhatsApp phone number.');
                }
            }).catch(err => {
                console.log('No registered phone number found', err);
                setPhoneNumber('');
                setErrorMessage('Error fetching phone number for selected buyer.');
            });
        } else {
            setPhoneNumber('');
        }
    }, [visible, selectedBuyer, supplierId]);

    const handleSend = async () => {
        setErrorMessage('');
        if (!selectedBuyer) {
            setErrorMessage('Please select a Buyer.');
            return;
        }
        if (!phoneNumber || !phoneNumber.trim()) {
            setErrorMessage('Selected buyer does not have a valid WhatsApp phone number.');
            return;
        }
        setLoading(true);
        try {
            const response = await sendWhatsAppProposal(proposalId, selectedBuyer.id, caption, phoneNumber.trim());
            setSent(true);
            setTimeout(() => {
                setVisible(false);
                setSent(false);
            }, 1500); // Close after showing success state
            if (onSuccess) onSuccess(response);
        } catch (error) {
            const msg = error.message || 'Failed to send WhatsApp message.';
            setErrorMessage(msg);
            if (onError) onError(error);
        } finally {
            setLoading(false);
        }
    };

    const footer = (
        <div className="d-flex justify-content-between w-100">
            <Button label="Cancel" icon="pi pi-times" onClick={() => setVisible(false)} className="p-button-text text-secondary" disabled={loading} />
            <Button label={sent ? "Sent!" : "Send to WhatsApp"} icon={sent ? "pi pi-check" : "pi pi-send"} onClick={handleSend} autoFocus loading={loading} severity={sent ? "success" : "primary"} />
        </div>
    );

    return (
        <>
            <Button 
                icon="pi pi-whatsapp" 
                rounded 
                outlined
                onClick={() => { setErrorMessage(''); setVisible(true); }} 
                style={{ width: '2rem', height: '2rem', color: '#25D366', borderColor: '#25D366' }}
                tooltip="Send WhatsApp"
                tooltipOptions={{ position: 'top', className: 'premium-tooltip' }}
            />
            
            <Dialog 
                header="Send WhatsApp Message" 
                visible={visible} 
                style={{ width: '600px' }} 
                footer={footer} 
                onHide={() => !loading && setVisible(false)}
            >
                <div className="d-flex flex-column gap-3 mt-2">
                    {errorMessage && (
                        <div className="alert alert-danger py-2 px-3 m-0 rounded" style={{ fontSize: '0.85rem' }}>
                            <i className="pi pi-exclamation-triangle me-2"></i>
                            {errorMessage}
                        </div>
                    )}

                    <div>
                        <label className="fw-bold mb-1 d-block" style={{ fontSize: '0.85rem' }}>
                            Select Buyer <span className="text-danger">*</span>
                        </label>
                        <Dropdown 
                            value={selectedBuyer} 
                            onChange={(e) => setSelectedBuyer(e.value)} 
                            options={buyers} 
                            optionLabel="name" 
                            placeholder="Select a Buyer" 
                            className="w-100 p-inputtext-sm" 
                            disabled={loading || sent}
                            filter
                        />
                    </div>

                    <div>
                        <label className="fw-bold mb-1 d-block" style={{ fontSize: '0.85rem' }}>Attachment PDF</label>
                        <div className="border rounded bg-light" style={{ height: '280px', overflow: 'hidden' }}>
                            {pdfBlobUrl ? (
                                <iframe src={`${pdfBlobUrl}#toolbar=0`} width="100%" height="100%" title="PDF Preview" style={{ border: 'none' }} />
                            ) : (
                                <div className="d-flex h-100 align-items-center justify-content-center text-muted">
                                    <i className="pi pi-spin pi-spinner me-2"></i> Loading PDF Preview...
                                </div>
                            )}
                        </div>
                    </div>
                    
                    <div>
                        <label className="fw-bold mb-1 d-block" style={{ fontSize: '0.85rem' }}>Message Caption</label>
                        <InputTextarea 
                            value={caption} 
                            onChange={(e) => setCaption(e.target.value)} 
                            rows={2} 
                            className="w-100 p-inputtext-sm" 
                            autoResize
                            disabled={loading || sent}
                        />
                    </div>
                </div>
            </Dialog>
        </>
    );
};

export default SendWhatsAppButton;

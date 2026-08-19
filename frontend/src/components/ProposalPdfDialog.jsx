import React, { useState, useEffect } from 'react';
import { Dialog } from 'primereact/dialog';
import { Button } from 'primereact/button';
import { downloadProposalPdf } from '../api/proposalApi';

const ProposalPdfDialog = ({ visible, onHide, proposalId }) => {
    const [pdfBlobUrl, setPdfBlobUrl] = useState(null);

    useEffect(() => {
        if (visible && proposalId) {
            downloadProposalPdf(proposalId).then(blob => {
                const url = URL.createObjectURL(blob);
                setPdfBlobUrl(url);
            }).catch(err => console.error('Failed to load PDF', err));
        }
    }, [visible, proposalId]);

    const handleDownload = () => {
        const link = document.createElement('a');
        link.href = pdfBlobUrl;
        link.download = `Proposal_${proposalId}.pdf`;
        link.click();
    };

    const handlePrint = () => {
        const iframe = document.createElement('iframe');
        iframe.style.display = 'none';
        iframe.src = pdfBlobUrl;
        document.body.appendChild(iframe);
        iframe.contentWindow.focus();
        iframe.contentWindow.print();
    };

    const footer = (
        <div>
            <Button label="Print" icon="pi pi-print" onClick={handlePrint} className="p-button-secondary" />
            <Button label="Download" icon="pi pi-download" onClick={handleDownload} autoFocus />
        </div>
    );

    return (
        <Dialog header={`Preview Proposal ${proposalId}`} visible={visible} style={{ width: '80vw', height: '90vh' }} onHide={onHide} footer={footer}>
            {pdfBlobUrl ? (
                <iframe src={pdfBlobUrl} width="100%" height="100%" title="PDF Preview" style={{ border: 'none' }} />
            ) : (
                <div>Loading PDF...</div>
            )}
        </Dialog>
    );
};

export default ProposalPdfDialog;

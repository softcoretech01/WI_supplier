import React, { useState } from 'react';
import { Button } from 'primereact/button';
import { Dialog } from 'primereact/dialog';
import { DataTable } from 'primereact/datatable';
import { Column } from 'primereact/column';
import { getProposalHistory } from '../api/proposalApi';

const ProposalHistoryButton = ({ proposalId }) => {
    const [visible, setVisible] = useState(false);
    const [historyLogs, setHistoryLogs] = useState([]);
    const [loading, setLoading] = useState(false);

    const openHistory = async () => {
        setVisible(true);
        setLoading(true);
        try {
            const data = await getProposalHistory(proposalId);
            setHistoryLogs(data.data || []);
        } catch (error) {
            console.error('Failed to load history', error);
        } finally {
            setLoading(false);
        }
    };

    const dateTemplate = (rowData) => {
        return new Date(rowData.created_at).toLocaleString();
    };
    
    const actionTemplate = (rowData) => {
        if (rowData.action_type === 'whatsapp_sent') return 'WhatsApp Sent';
        if (rowData.action_type === 'rate_updated') return 'Rate Updated';
        return rowData.action_type;
    };

    return (
        <>
            <Button 
                icon="pi pi-history" 
                rounded 
                outlined
                onClick={openHistory} 
                style={{ width: '2rem', height: '2rem', color: '#6366f1', borderColor: '#818cf8' }}
                tooltip="View History"
                tooltipOptions={{ position: 'top', className: 'premium-tooltip' }}
            />
            
            <Dialog 
                header="Proposal History" 
                visible={visible} 
                style={{ width: '600px' }} 
                onHide={() => setVisible(false)}
            >
                <DataTable value={historyLogs} loading={loading} emptyMessage="No history logs found." stripedRows className="mt-2">
                    <Column field="created_at" header="Date" body={dateTemplate} style={{ width: '35%' }}></Column>
                    <Column field="buyer_name" header="Buyer Name" style={{ width: '35%' }}></Column>
                    <Column field="action_type" header="Action" body={actionTemplate}></Column>
                </DataTable>
            </Dialog>
        </>
    );
};

export default ProposalHistoryButton;

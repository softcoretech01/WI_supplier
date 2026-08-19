import React, { useState } from 'react';
import { Dropdown } from 'primereact/dropdown';
import { Button } from 'primereact/button';
import { DataTable } from 'primereact/datatable';
import { Column } from 'primereact/column';
import { InputText } from 'primereact/inputtext';

export default function BuyerSelection({ proposalData, onBack, onNext }) {
  const [buyer, setBuyer] = useState(null);
  const [amount, setAmount] = useState('');
  const [location, setLocation] = useState(null);

  const buyers = [{ name: 'Global Textiles Ltd' }, { name: 'EuroWeave Industries' }, { name: 'Asia Fabrica' }];
  const locations = [{ name: 'New York', code: 'NY' }, { name: 'London', code: 'LDN' }];

  const handleNext = () => {
    onNext({ buyer, location, amount });
  };

  const buyerBodyTemplate = () => (
    <Dropdown value={buyer} onChange={(e) => setBuyer(e.value)} options={buyers} optionLabel="name" placeholder="Select Buyer" filter className="p-inputtext-sm w-100" style={{ minWidth: '12rem' }} />
  );

  const amountBodyTemplate = () => (
    <InputText value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="Amount" className="p-inputtext-sm w-100" style={{ minWidth: '8rem' }} />
  );

  return (
    <div className="enterprise-card p-4">
      <div className="d-flex align-items-center gap-3 mb-4">
        <div style={{ backgroundColor: '#e2e8f0', borderRadius: '50%', width: '48px', height: '48px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <i className="pi pi-whatsapp" style={{ color: '#25D366', fontSize: '1.8rem' }}></i>
        </div>
        <div>
          <h2 className="page-title m-0">Send Proposal via WhatsApp</h2>
          <span style={{ color: '#64748b', fontSize: '0.9rem' }}>Review details and select a buyer</span>
        </div>
      </div>
      
      {/* Selected Proposal Data */}
      <div className="mb-5 p-4 shadow-sm" style={{ backgroundColor: '#ffffff', borderRadius: '12px', border: '1px solid #e2e8f0' }}>
        <div style={{ fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.5px', fontWeight: 700, color: '#64748b', marginBottom: '1rem' }}>Selected Proposal</div>
        <DataTable value={proposalData ? [proposalData] : []} responsiveLayout="scroll" emptyMessage="No proposal selected." className="p-datatable-sm">
          <Column field="proposalNo" header="Pro No" />
          <Column field="companyName" header="Company Name" />
          <Column field="date" header="Pro Date" />
          <Column field="machine" header="Machine" />
          <Column field="model" header="Model" />
          <Column field="width" header="Width" />
          <Column field="priority" header="Priority" />
          <Column field="remarks" header="Remarks" style={{ minWidth: '10rem' }} />
          <Column header="Select Buyer" body={buyerBodyTemplate} />
          <Column header="Custom Amount" body={amountBodyTemplate} />
        </DataTable>
      </div>



      <div className="d-flex gap-3 pt-4" style={{ borderTop: '1px solid #f1f5f9' }}>
        <Button label="Back to Search" icon="pi pi-arrow-left" severity="secondary" outlined onClick={onBack} style={{ borderRadius: '8px' }} />
        <Button label="Send to WhatsApp" icon="pi pi-send" onClick={handleNext} disabled={!buyer} style={{ borderRadius: '8px', backgroundColor: '#25D366', borderColor: '#25D366' }} />
      </div>
    </div>
  );
}

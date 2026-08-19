import React, { useState, useRef } from 'react';
import { Toast } from 'primereact/toast';
import { Dialog } from 'primereact/dialog';
import { Button } from 'primereact/button';
import ProposalFilter from './components/ProposalFilter';
import WhatsAppInbox from './components/WhatsAppInbox';

function App() {
  const [proposalData, setProposalData] = useState(null);
  const [showProposalDialog, setShowProposalDialog] = useState(false);
  const [view, setView] = useState('proposal'); // 'proposal' | 'inbox'
  const toast = useRef(null);

  const handleWhatsApp = (data) => {
    toast.current.show({ severity: 'success', summary: 'WhatsApp', detail: `Proposal sent via WhatsApp!`, life: 3000 });
  };

  const handleSave = () => {
    toast.current.show({ severity: 'success', summary: 'Success', detail: 'Proposal Saved', life: 3000 });
  };

  const handleGenerate = () => {
    setShowProposalDialog(true);
  };


  const printProposal = () => {
    window.print();
  };

  return (
    <div className="layout-wrapper">
      <Toast ref={toast} />
      
      {/* Left Sidebar Menu */}
      <div className="layout-sidebar">
        <div className="sidebar-logo">
          <i className="pi pi-box text-primary text-2xl mr-2"></i>
          <span className="font-bold text-xl text-gray-800">eTex USA</span>
        </div>
        <div className="sidebar-menu">
          <div className="menu-category">WhatsApp Integration</div>
          <ul className="menu-list">
            <li className={`menu-item ${view === 'proposal' ? 'active' : ''}`} style={{ cursor: 'pointer' }} onClick={() => setView('proposal')}>
              <div className="step-indicator">1</div>
              <span className="menu-label">Proposal</span>
            </li>
            <li className={`menu-item ${view === 'inbox' ? 'active' : ''}`} style={{ cursor: 'pointer' }} onClick={() => setView('inbox')}>
              <div className="step-indicator"><i className="pi pi-comments"></i></div>
              <span className="menu-label">WhatsApp Inbox</span>
            </li>
          </ul>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="layout-main">
        <div className="main-content container-fluid">
          <div className="fade-in">
            {view === 'proposal'
              ? <ProposalFilter onWhatsApp={handleWhatsApp} />
              : <WhatsAppInbox />}
          </div>
        </div>
      </div>

      <Dialog 
        header={<span className="fw-bold" style={{ color: '#0f172a', fontSize: '1.1rem' }}>Document Preview</span>} 
        visible={showProposalDialog} 
        style={{ width: '70vw', maxWidth: '900px' }} 
        contentStyle={{ backgroundColor: '#f1f5f9', padding: '2rem 1.5rem' }}
        onHide={() => setShowProposalDialog(false)}
        footer={
          <div className="d-flex justify-content-end gap-3 pt-3 border-top mt-2">
            <Button label="Cancel" icon="pi pi-times" onClick={() => setShowProposalDialog(false)} className="p-button-text" />
            <Button label="Print / Save PDF" icon="pi pi-print" onClick={printProposal} className="btn-generate px-4 py-2" autoFocus />
          </div>
        }
      >
        <div className="bg-white mx-auto" id="printable-proposal" style={{ maxWidth: '800px', padding: '3.5rem', border: '1px solid #e2e8f0', borderRadius: '4px' }}>
          
          {/* Minimalist B&W Header */}
          <div className="d-flex justify-content-between align-items-center mb-5 pb-4" style={{ borderBottom: '2px solid #000' }}>
            <div className="d-flex align-items-center">
              <i className="pi pi-box me-2" style={{ fontSize: '1.5rem', color: '#000' }}></i>
              <div>
                <h5 className="fw-bolder mb-0" style={{ color: '#000', letterSpacing: '-0.5px' }}>SupplierHub</h5>
                <span style={{ color: '#555', fontSize: '0.8rem' }}>Official Proposal Document</span>
              </div>
            </div>
            <div className="text-end">
              <h2 className="fw-bolder mb-0" style={{ color: '#000', letterSpacing: '-1px' }}>PROPOSAL</h2>
              <span className="fw-bold" style={{ color: '#000', letterSpacing: '1px', fontSize: '0.9rem' }}>#{proposalData?.proposalNo || 'PRP-000'}</span>
            </div>
          </div>

          {/* Contact Grid - Minimal B&W */}
          <div className="row mx-0 mb-5 pb-4" style={{ borderBottom: '1px solid #ccc' }}>
            <div className="col-6 px-2">
              <h6 className="text-uppercase fw-bold mb-3" style={{ color: '#555', letterSpacing: '0.5px', fontSize: '0.7rem' }}>Prepared For</h6>
              <h6 className="fw-bolder mb-1 fs-5" style={{ color: '#000' }}>{proposalData?.buyer?.name || 'N/A'}</h6>
              <p className="mb-0 small" style={{ color: '#555', lineHeight: '1.6' }}>
                Location: {proposalData?.location?.name || 'N/A'}<br/>
                Issue Date: {new Date().toLocaleDateString()}
              </p>
            </div>
            <div className="col-6 px-2 text-end">
              <h6 className="text-uppercase fw-bold mb-3" style={{ color: '#555', letterSpacing: '0.5px', fontSize: '0.7rem' }}>Provided By</h6>
              <h6 className="fw-bolder mb-1 fs-5" style={{ color: '#000' }}>{proposalData?.supplierName || 'N/A'}</h6>
              <p className="mb-0 small" style={{ color: '#555', lineHeight: '1.6' }}>
                Model: {proposalData?.model || 'N/A'}<br/>
                Valid Until: {proposalData?.date || 'N/A'}
              </p>
            </div>
          </div>

          {/* Minimal B&W Table */}
          <div className="mb-4">
            <table className="table table-borderless mb-0">
              <thead>
                <tr style={{ borderBottom: '2px solid #000' }}>
                  <th className="text-uppercase fw-bolder py-2 px-2" style={{ color: '#000', fontSize: '0.75rem', letterSpacing: '1px' }}>Description</th>
                  <th className="text-uppercase fw-bolder py-2 text-end" style={{ color: '#000', fontSize: '0.75rem', letterSpacing: '1px' }}>Rate</th>
                  <th className="text-uppercase fw-bolder py-2 text-end px-2" style={{ color: '#000', fontSize: '0.75rem', letterSpacing: '1px' }}>Total</th>
                </tr>
              </thead>
              <tbody>
                <tr style={{ borderBottom: '1px solid #eee' }}>
                  <td className="py-3 px-2">
                    <strong style={{ color: '#000', fontSize: '0.95rem' }}>Standard Component Rate</strong>
                    <div style={{ color: '#555', fontSize: '0.8rem', marginTop: '2px' }}>Based on selected {proposalData?.model || 'Model'} specs</div>
                  </td>
                  <td className="py-3 text-end align-middle" style={{ color: '#333', fontSize: '0.95rem' }}>$45.00</td>
                  <td className="py-3 text-end align-middle fw-bolder px-2" style={{ color: '#000', fontSize: '0.95rem' }}>$45.00</td>
                </tr>
                <tr style={{ borderBottom: '1px solid #eee' }}>
                  <td className="py-3 px-2">
                    <strong style={{ color: '#000', fontSize: '0.95rem' }}>Logistics & Handling</strong>
                    <div style={{ color: '#555', fontSize: '0.8rem', marginTop: '2px' }}>Regional shipping estimate</div>
                  </td>
                  <td className="py-3 text-end align-middle" style={{ color: '#333', fontSize: '0.95rem' }}>$12.50</td>
                  <td className="py-3 text-end align-middle fw-bolder px-2" style={{ color: '#000', fontSize: '0.95rem' }}>$12.50</td>
                </tr>
              </tbody>
            </table>
          </div>
          
          {/* Minimal B&W Total Box */}
          <div className="d-flex justify-content-end mb-5">
            <div className="p-3" style={{ minWidth: '280px', borderTop: '2px solid #000' }}>
              <div className="d-flex justify-content-between align-items-center mb-2">
                <span className="text-uppercase fw-bold" style={{ color: '#555', fontSize: '0.75rem', letterSpacing: '1px' }}>Subtotal</span>
                <span className="fw-bold" style={{ color: '#000' }}>$57.50</span>
              </div>
              <div className="d-flex justify-content-between align-items-center mb-2 pb-2" style={{ borderBottom: '1px solid #eee' }}>
                <span className="text-uppercase fw-bold" style={{ color: '#555', fontSize: '0.75rem', letterSpacing: '1px' }}>Tax (0%)</span>
                <span className="fw-bold" style={{ color: '#000' }}>$0.00</span>
              </div>
              <div className="d-flex justify-content-between align-items-center pt-1">
                <span className="text-uppercase fw-bolder" style={{ color: '#000', fontSize: '0.9rem', letterSpacing: '1px' }}>Total Amount</span>
                <span className="fw-bolder" style={{ color: '#000', fontSize: '1.5rem', letterSpacing: '-0.5px' }}>$57.50</span>
              </div>
            </div>
          </div>

          {/* Minimal B&W Footer */}
          <div className="text-center mt-5 pt-4" style={{ borderTop: '1px solid #ccc' }}>
            <p className="mb-1 fw-bold" style={{ color: '#333' }}>Thank you for your business.</p>
            <p style={{ color: '#555', fontSize: '0.75rem' }}>If you have any questions about this proposal, please contact <span className="fw-bold" style={{ color: '#000' }}>contact@supplierhub.com</span></p>
          </div>
          
        </div>
      </Dialog>
    </div>
  );
}

export default App;

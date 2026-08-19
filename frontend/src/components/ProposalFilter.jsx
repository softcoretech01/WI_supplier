import React, { useState, useEffect } from 'react';
import { Dropdown } from 'primereact/dropdown';
import { Calendar } from 'primereact/calendar';
import { DataTable } from 'primereact/datatable';
import { Column } from 'primereact/column';
import { Button } from 'primereact/button';
import { Dialog } from 'primereact/dialog';
import { PickList } from 'primereact/picklist';
import { InputNumber } from 'primereact/inputnumber';

// API Imports
import { getSuppliers } from '../api/supplierApi';
import { getModels } from '../api/machineApi';
import { getBuyers } from '../api/buyerApi';
import { searchProposals, updateRate, assignBuyers } from '../api/proposalApi';
import SendWhatsAppButton from './SendWhatsAppButton';
import ProposalHistoryButton from './ProposalHistoryButton';
import ProposalPdfDialog from './ProposalPdfDialog';
import MessagesDialog from './MessagesDialog';

export default function ProposalFilter({ onWhatsApp }) {
  const [model, setModel] = useState(null);
  const [supplier, setSupplier] = useState(null);
  const [dateTo, setDateTo] = useState(new Date());
  const [dateFrom, setDateFrom] = useState(() => {
    const d = new Date();
    d.setMonth(d.getMonth() - 1);
    return d;
  });
  const [selectedBuyers, setSelectedBuyers] = useState({});
  const [activeRow, setActiveRow] = useState(null);

  // Data States
  const [suppliers, setSuppliers] = useState([]);
  const [models, setModels] = useState([]);
  const [proposals, setProposals] = useState([]);
  const [loading, setLoading] = useState(false);

  // Pagination state
  const [first, setFirst] = useState(0);
  const [rows, setRows] = useState(10);
  const [totalRecords, setTotalRecords] = useState(0);

  // PickList dialog state
  const [showBuyerDialog, setShowBuyerDialog] = useState(false);
  const [sourceBuyers, setSourceBuyers] = useState([]);
  const [targetBuyers, setTargetBuyers] = useState([]);
  const [selectedBuyersMap, setSelectedBuyersMap] = useState({});

  // Rate Edit state
  const [manualRates, setManualRates] = useState({});
  const [showRateDialog, setShowRateDialog] = useState(false);
  const [tempManualRate, setTempManualRate] = useState(null);

  // Status tracking state
  const [sentStatus, setSentStatus] = useState({});

  // Message dialog state
  const [showMessagesDialog, setShowMessagesDialog] = useState(false);

  // PDF state
  const [showPdf, setShowPdf] = useState(false);

  // Fetch initial suppliers on mount
  useEffect(() => {
    getSuppliers().then(res => {
      if (res && res.data) setSuppliers(res.data.map(s => ({ name: s.sName, code: s.SupplierId })));
    }).catch(err => console.error("Suppliers Error", err));
  }, []);

  // Fetch models whenever supplier changes
  useEffect(() => {
    setModel(null); // Reset model when supplier changes
    const supplierId = supplier ? supplier.code : null;
    getModels(supplierId).then(res => {
      if (res && res.data) setModels(res.data.map(m => ({ name: m.modelName, code: m.mModelId })));
    }).catch(err => console.error("Models Error", err));
  }, [supplier]);

  // Fetch buyers whenever the dialog opens — always reload fresh for the current row
  useEffect(() => {
    if (showBuyerDialog && activeRow) {
      setSourceBuyers([]);
      setTargetBuyers([]);
      const supplierId = activeRow.supplierId || (supplier ? supplier.code : null);
      getBuyers(supplierId).then(res => {
        if (res && res.data) {
          const allBuyers = res.data.map(b => ({
            id: b.BuyerId,
            name: b.bName
          }));

          const alreadySelected = selectedBuyersMap[activeRow.id] || [];
          const selectedIds = new Set(alreadySelected.map(b => b.id));

          const remainingBuyers = allBuyers.filter(b => !selectedIds.has(b.id));

          setSourceBuyers(remainingBuyers);
          setTargetBuyers(alreadySelected);
        }
      }).catch(err => console.error("Buyers Error", err));
    }
  }, [showBuyerDialog, activeRow, selectedBuyersMap, supplier]);

  // Update auto-fetch to only happen once if we want, or rely on pagination/state changes
  // Let's use a standard useEffect to fetch data when first/rows/filters change
  useEffect(() => {
    handleSearch();
  }, [first, rows]);

  const handleSearchClick = () => {
    setFirst(0); // Reset to first page on new search
    handleSearch(0, rows);
  };

  const handleSearch = (currentFirst = first, currentRows = rows, overrideDateFrom = dateFrom, overrideDateTo = dateTo) => {
    setLoading(true);
    searchProposals({
      supplier_id: supplier ? supplier.code : null,
      model_id: model ? model.code : null,
      from_date: overrideDateFrom ? overrideDateFrom.toISOString() : null,
      to_date: overrideDateTo ? overrideDateTo.toISOString() : null,
      first: currentFirst,
      rows: currentRows
    }).then(res => {
      if (res && res.data) {
        const items = res.data.items || res.data; // Handle updated API response
        const total = res.data.totalRecords || 0;

        // Map ERP fields to table fields
        const mapped = items.map(p => ({
          id: p.pkPropasalId,
          proposalNo: p.vpropasalno,
          companyName: p.supplier?.vSupplierName || 'Unknown',
          supplierId: p.fkSupplierId,
          date: p.dPropasalDate ? new Date(p.dPropasalDate).toLocaleDateString() : '',
          machine: p.machine || 'N/A',
          model: p.model || 'N/A',
          width: p.width || 'N/A',
          priority: 'Normal',
          defaultRate: parseFloat(p.Rate) || 0,
          detailId: p.pkPropasalDtlId,
          unreadMessages: 0,
          remarks: p.vRemarks,
          whatsappStatus: p.whatsapp_status
        }));
        setProposals(mapped);
        setTotalRecords(total);
      }
    }).catch(err => console.error("Search Error", err))
      .finally(() => setLoading(false));
  };

  const handleClear = () => {
    setSupplier(null);
    setModel(null);
    setDateTo(new Date());

    const d = new Date();
    d.setMonth(d.getMonth() - 1);
    setDateFrom(d);
    setFirst(0);
    setProposals([]);
    setTotalRecords(0);
    // Data will be fetched via useEffect when state updates
  };

  const statusBodyTemplate = (rowData) => {
    const status = sentStatus[rowData.id] || rowData.whatsappStatus;
    if (status) {
      return <span className="badge" style={{ backgroundColor: '#dcfce7', color: '#166534', padding: '0.4rem 0.6rem', border: '1px solid #bbf7d0', borderRadius: '6px' }}><i className="pi pi-check-circle me-1"></i>Completed</span>;
    }
    return null;
  };

  const amountBodyTemplate = (rowData) => {
    const isManual = manualRates[rowData.detailId] !== undefined && manualRates[rowData.detailId] !== null;
    const value = isManual ? manualRates[rowData.detailId] : rowData.defaultRate;
    return (
      <span className={isManual ? 'fw-bold text-success' : ''}>
        {new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(value || 0)}
      </span>
    );
  };

  const actionBodyTemplate = (rowData) => {
    return (
      <div className="d-flex align-items-center justify-content-center gap-2">
        <Button icon="pi pi-user" rounded outlined style={{ width: '2rem', height: '2rem', color: '#f97316', borderColor: '#fdba74' }} onClick={() => { setActiveRow(rowData); setShowBuyerDialog(true); }} tooltip="Assign Buyers" tooltipOptions={{ position: 'top', className: 'premium-tooltip' }} />
        <Button icon="pi pi-indian-rupee" rounded outlined style={{ width: '2rem', height: '2rem', color: '#0ea5e9', borderColor: '#7dd3fc' }} onClick={() => { setActiveRow(rowData); setTempManualRate(rowData.defaultRate); setShowRateDialog(true); }} tooltip="Edit Rate" tooltipOptions={{ position: 'top', className: 'premium-tooltip' }} />
        <SendWhatsAppButton proposalId={rowData.id} buyerId={1} supplierId={rowData.supplierId} onSuccess={() => {
          setSentStatus(prev => ({ ...prev, [rowData.id]: true }));
          if (onWhatsApp) onWhatsApp();
        }} />
        <ProposalHistoryButton proposalId={rowData.id} />
        <Button icon="pi pi-envelope" rounded outlined severity="secondary" style={{ width: '2rem', height: '2rem' }} badge={rowData.unreadMessages > 0 ? rowData.unreadMessages.toString() : null} badgeClassName="p-badge-danger" onClick={() => { setActiveRow(rowData); setShowMessagesDialog(true); }} tooltip="Messages" tooltipOptions={{ position: 'top', className: 'premium-tooltip' }} />
      </div>
    );
  };

  return (
    <div className="enterprise-card">
      <h2 className="page-title">Supplier Proposal</h2>

      <div className="row g-3 mb-4 align-items-end">
        <div className="col-md-2">
          <label className="field-label text-secondary fw-semibold mb-1"><i className="pi pi-building me-2" style={{ color: '#6366f1' }}></i>Supplier Name</label>
          <Dropdown value={supplier} onChange={(e) => setSupplier(e.value)} options={suppliers} optionLabel="name"
            placeholder="Select Supplier" filter panelClassName="compact-dropdown" className="w-100"
            virtualScrollerOptions={{ itemSize: 38 }} filterPlaceholder="Search..." />
        </div>
        <div className="col-md-2">
          <label className="field-label text-secondary fw-semibold mb-1"><i className="pi pi-box me-2" style={{ color: '#6366f1' }}></i>Model</label>
          <Dropdown value={model} onChange={(e) => setModel(e.value)} options={models} optionLabel="name"
            placeholder="Select Model" filter panelClassName="compact-dropdown" className="w-100" />
        </div>
        <div className="col-md-2">
          <label className="field-label text-secondary fw-semibold mb-1"><i className="pi pi-calendar-plus me-2" style={{ color: '#6366f1' }}></i>Date From</label>
          <Calendar value={dateFrom} onChange={(e) => { setDateFrom(e.value); setFirst(0); handleSearch(0, rows, e.value, dateTo); }} showIcon placeholder="dd/mm/yyyy" className="w-100" />
        </div>
        <div className="col-md-2">
          <label className="field-label text-secondary fw-semibold mb-1"><i className="pi pi-calendar-minus me-2" style={{ color: '#6366f1' }}></i>Date To</label>
          <Calendar value={dateTo} onChange={(e) => { setDateTo(e.value); setFirst(0); handleSearch(0, rows, dateFrom, e.value); }} showIcon placeholder="dd/mm/yyyy" className="w-100" />
        </div>
        <div className="col-md-3 d-flex gap-2">
          <Button label="Search" icon="pi pi-search" onClick={handleSearchClick} loading={loading} size="small" className="btn-compact w-100 shadow-sm" style={{ backgroundColor: '#6366f1', borderColor: '#6366f1' }} />
          <Button label="Clear" icon="pi pi-refresh" onClick={handleClear} severity="secondary" outlined size="small" className="btn-compact w-100 shadow-sm" />
        </div>
      </div>

      <DataTable value={proposals} loading={loading} responsiveLayout="scroll" emptyMessage="No proposals found in database." stripedRows className="p-datatable-sm" style={{ border: '1px solid #e2e8f0', borderRadius: '8px', overflow: 'hidden' }}
        lazy paginator first={first} rows={rows} totalRecords={totalRecords} onPage={(e) => { setFirst(e.first); setRows(e.rows); }}>
        <Column field="proposalNo" header="Pro No" style={{ whiteSpace: 'nowrap', minWidth: '6rem' }} />
        <Column field="companyName" header={<>Company Name</>} style={{ minWidth: '12rem' }} />
        <Column field="date" header="Pro Date" style={{ whiteSpace: 'nowrap' }} />
        <Column field="machine" header="Machine" />
        <Column field="model" header="Model" />
        <Column field="width" header="Width" />
        <Column field="priority" header="Priority" />
        <Column field="remarks" header="Remarks" style={{ minWidth: '15rem', fontSize: '0.85rem' }} />
        <Column header={<>Amount</>} body={amountBodyTemplate} style={{ whiteSpace: 'nowrap' }} />
        <Column header={<>Status</>} body={statusBodyTemplate} style={{ whiteSpace: 'nowrap', textAlign: 'center' }} />
        <Column header="Actions" body={actionBodyTemplate} align="center" style={{ minWidth: '100px' }} />
      </DataTable>

      <ProposalPdfDialog visible={showPdf} onHide={() => setShowPdf(false)} proposalId={activeRow?.id} />
      <MessagesDialog visible={showMessagesDialog} onHide={() => setShowMessagesDialog(false)} proposalId={activeRow?.proposalNo} />

      <Dialog header="Edit Amount" visible={showRateDialog} style={{ width: '400px' }} onHide={() => setShowRateDialog(false)}>
        <div className="d-flex flex-column gap-3 mt-3">
          <div>
            <label className="fw-bold mb-1 d-block">Original Rate</label>
            <div>{new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(activeRow?.defaultRate || 0)}</div>
          </div>
          <div>
            <label className="fw-bold mb-1 d-block">Latest  Rate</label>
            <InputNumber value={tempManualRate} onValueChange={(e) => setTempManualRate(e.value)} mode="currency" currency="INR" locale="en-IN" className="w-100" />
          </div>
          <div className="d-flex justify-content-end gap-2 mt-2">
            <Button label="Cancel" icon="pi pi-times" onClick={() => setShowRateDialog(false)} className="p-button-text" />
            <Button label="Save" icon="pi pi-check" onClick={() => {
              if (!activeRow?.detailId) {
                alert("Missing detail ID for this proposal.");
                return;
              }
              updateRate(activeRow.detailId, tempManualRate).then(() => {
                setManualRates({ ...manualRates, [activeRow.detailId]: tempManualRate });
                setShowRateDialog(false);
              }).catch(err => {
                console.error("Failed to update rate", err);
                alert("Failed to update rate. Please try again.");
              });
            }} autoFocus />
          </div>
        </div>
      </Dialog>

      <Dialog header={<span className="fw-bold fs-5">Assign Buyers</span>} visible={showBuyerDialog} style={{ width: '700px', borderRadius: '12px' }} onHide={() => setShowBuyerDialog(false)} headerClassName="border-0 pb-2" contentClassName="pt-2">
        <div className="mt-2">
          <PickList
            source={sourceBuyers}
            target={targetBuyers}
            onChange={(e) => {
              setSourceBuyers(e.source);
              setTargetBuyers(e.target);
            }}
            itemTemplate={(item) => (
              <div className="d-flex flex-column py-1 justify-content-center">
                <span className="fw-bold text-dark" style={{ fontSize: '13px' }}>{item.name}</span>
              </div>
            )}
            sourceHeader="Waiting List"
            targetHeader="Selected Buyers"
            showSourceControls={false}
            showTargetControls={false}
            sourceStyle={{ height: '250px' }}
            targetStyle={{ height: '250px' }}
            className="custom-picklist"
          />
          <div className="d-flex justify-content-end align-items-center gap-3 mt-4 mb-2">
            <Button label="Cancel" icon="pi pi-times" onClick={() => setShowBuyerDialog(false)} className="p-button-text text-secondary fw-bold p-0 m-0" style={{ boxShadow: 'none' }} />
            <Button label="Save Selection" icon="pi pi-check" className="p-button-success fw-bold px-4" style={{ borderRadius: '8px', background: '#10b981', borderColor: '#10b981' }} onClick={() => {
              if (!activeRow?.id) return;
              const selectedIds = targetBuyers.map(b => b.id);
              assignBuyers(activeRow.id, selectedIds).then(() => {
                setSelectedBuyersMap(prev => ({ ...prev, [activeRow.id]: targetBuyers }));
                setShowBuyerDialog(false);
                setTargetBuyers([]);
              }).catch(err => console.error("Failed to assign buyers", err));
            }} />
          </div>
        </div>
      </Dialog>
    </div>
  );
}

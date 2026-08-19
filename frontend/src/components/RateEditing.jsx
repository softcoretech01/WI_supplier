import React, { useState } from 'react';
import { DataTable } from 'primereact/datatable';
import { Column } from 'primereact/column';
import { InputNumber } from 'primereact/inputnumber';
import { ToggleButton } from 'primereact/togglebutton';
import { InputText } from 'primereact/inputtext';
import { InputTextarea } from 'primereact/inputtextarea';
import { Button } from 'primereact/button';

export default function RateEditing({ proposalData, onBack, onSave, onGenerate, onWhatsApp }) {
  const [items, setItems] = useState([
    { id: 1, itemName: 'Laptop', quantity: 10, unit: 'pcs', rate: 1000 },
    { id: 2, itemName: 'Mouse', quantity: 50, unit: 'pcs', rate: 20 },
  ]);

  const [waitList, setWaitList] = useState(false);
  const [waitListReason, setWaitListReason] = useState('');
  const [remarks, setRemarks] = useState('');

  const onRowEditComplete = (e) => {
    let _items = [...items];
    let { newData, index } = e;
    _items[index] = newData;
    setItems(_items);
  };

  const rateEditor = (options) => {
    return (
      <InputNumber value={options.value} onValueChange={(e) => options.editorCallback(e.value)} mode="currency" currency="USD" locale="en-US" />
    );
  };

  const totalBodyTemplate = (rowData) => {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(rowData.quantity * rowData.rate);
  };

  const rateBodyTemplate = (rowData) => {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(rowData.rate);
  };

  const subtotal = items.reduce((acc, item) => acc + (item.quantity * item.rate), 0);
  const discount = subtotal * 0.1; // 10% discount for demo
  const gst = (subtotal - discount) * 0.05; // 5% GST
  const grandTotal = subtotal - discount + gst;

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value);
  };

  return (
    <div className="pb-5">
      <div className="enterprise-card">
        <h2 className="page-title">Proposal Rate</h2>

        <DataTable value={items} editMode="row" dataKey="id" onRowEditComplete={onRowEditComplete} responsiveLayout="scroll" className="mb-4">
          <Column field="itemName" header="Item Name" />
          <Column field="quantity" header="Quantity" />
          <Column field="unit" header="Unit" />
          <Column field="rate" header="Rate" body={rateBodyTemplate} editor={(options) => rateEditor(options)} />
          <Column header="Total" body={totalBodyTemplate} />
          <Column rowEditor headerStyle={{ width: '10%', minWidth: '8rem' }} bodyStyle={{ textAlign: 'center' }} />
        </DataTable>

        <div className="row mt-4">
          <div className="col-md-6">
            <h5 className="mb-3 text-muted">Additional Details</h5>
            <div className="mb-3 flex align-items-center gap-3">
              <label className="field-label mb-0">Wait List</label>
              <ToggleButton checked={waitList} onChange={(e) => setWaitList(e.value)} onLabel="Yes" offLabel="No" onIcon="pi pi-check" offIcon="pi pi-times" className="w-6rem" />
            </div>

            {waitList && (
              <div className="mb-3">
                <label className="field-label">Wait List Reason</label>
                <InputText value={waitListReason} onChange={(e) => setWaitListReason(e.target.value)} />
              </div>
            )}

            <div className="mb-3">
              <label className="field-label">Remarks</label>
              <InputTextarea value={remarks} onChange={(e) => setRemarks(e.target.value)} rows={3} autoResize />
            </div>
          </div>

          <div className="col-md-6">
            <div className="card bg-light">
              <div className="card-body">
                <h5 className="mb-3 text-muted border-bottom pb-2">Summary</h5>
                <div className="d-flex justify-content-between mb-2">
                  <span>Subtotal</span>
                  <strong>{formatCurrency(subtotal)}</strong>
                </div>
                <div className="d-flex justify-content-between mb-2 text-danger">
                  <span>Discount (10%)</span>
                  <strong>-{formatCurrency(discount)}</strong>
                </div>
                <div className="d-flex justify-content-between mb-2">
                  <span>GST (5%)</span>
                  <strong>{formatCurrency(gst)}</strong>
                </div>
                <hr />
                <div className="d-flex justify-content-between fs-5">
                  <strong>Grand Total</strong>
                  <strong className="text-primary">{formatCurrency(grandTotal)}</strong>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="sticky-footer-action-bar">
        <Button label="Back" icon="pi pi-arrow-left" severity="secondary" outlined onClick={onBack} />
        <Button label="Save" icon="pi pi-save" onClick={onSave} className="p-button-outlined" />
        <Button label="Generate Proposal" icon="pi pi-file-pdf" onClick={onGenerate} className="btn-generate" />
        <Button label="Send WhatsApp" icon="pi pi-whatsapp" className="btn-whatsapp" onClick={onWhatsApp} />
      </div>
    </div>
  );
}

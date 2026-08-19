from fastapi import APIRouter, Depends, Body, HTTPException
from typing import Optional
from pydantic import BaseModel
from app.services.proposal_service import ProposalService
from app.api.deps import get_proposal_service
from app.api.responses import StandardResponse, success_response

router = APIRouter(prefix="/api/proposals", tags=["Proposals"])

class ProposalSearchFilter(BaseModel):
    supplier_id: Optional[int] = None
    model_id: Optional[int] = None
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    first: Optional[int] = 0
    rows: Optional[int] = 10

@router.post("/search", response_model=StandardResponse[dict], responses={
    200: {"description": "Successful Response", "content": {"application/json": {"example": {"success": True, "message": "Success", "data": [{"id": 1, "supplier": "Test Supplier"}]}}}},
    400: {"description": "Validation Error"}
})
def search_proposals(
    filters: ProposalSearchFilter = Body(..., example={"supplier_id": 1, "model_id": 2, "from_date": "2024-01-01", "to_date": "2024-12-31"}),
    service: ProposalService = Depends(get_proposal_service)
):
    proposals, total_count = service.search_proposals(
        supplier_id=filters.supplier_id,
        model_id=filters.model_id,
        from_date=filters.from_date,
        to_date=filters.to_date,
        first=filters.first,
        rows=filters.rows
    )
        
    result = []
    supplier_cache = {}
    
    # Bulk fetch machine and model details
    proposal_ids = [p.pkPropasalId for p in proposals]
    detail_map = {}
    machine_map = {}
    model_map = {}
    
    if proposal_ids:
        from app.models.proposal_detail import ProposalDetail
        from app.models.machine import Machine
        from app.models.machine_model import MachineModel
        
        details = service.proposal_repo.db.query(ProposalDetail).filter(ProposalDetail.fkPropasalId.in_(proposal_ids)).all()
        for d in details:
            if d.fkPropasalId not in detail_map:
                detail_map[d.fkPropasalId] = d
                
        machine_ids = {d.fkMachineId for d in detail_map.values() if d.fkMachineId}
        if machine_ids:
            machines = service.proposal_repo.db.query(Machine).filter(Machine.MachineId.in_(machine_ids)).all()
            machine_map = {m.MachineId: m.MName for m in machines}
            
        model_ids = {d.fkmModelid for d in detail_map.values() if d.fkmModelid}
        if model_ids:
            models = service.proposal_repo.db.query(MachineModel).filter(MachineModel.mModelId.in_(model_ids)).all()
            model_map = {m.mModelId: m.modelName for m in models}
            
    # Fetch whatsapp statuses from MySQL
    wa_statuses = {}
    if proposal_ids:
        from app.db.mysql_database import MySQLSessionLocal
        from app.models.history_log import HistoryLog
        mysql_db = MySQLSessionLocal()
        try:
            logs = mysql_db.query(HistoryLog).filter(
                HistoryLog.proposal_id.in_(proposal_ids),
                HistoryLog.action_type == 'whatsapp_sent'
            ).all()
            for log in logs:
                wa_statuses[log.proposal_id] = log.new_value
        except Exception as e:
            print("Error fetching from MySQL:", e)
        finally:
            mysql_db.close()

    supplier_ids = {p.fkSupplierId for p in proposals if p.fkSupplierId}
    if supplier_ids:
        from app.models.supplier import Supplier
        suppliers = service.supplier_repo.db.query(Supplier).filter(Supplier.SupplierId.in_(supplier_ids)).all()
        supplier_cache = {s.SupplierId: s.sName for s in suppliers}

    for p in proposals:
        supplier_name = supplier_cache.get(p.fkSupplierId, "Unknown") if p.fkSupplierId else "Unknown"
            
        # Get machine & model details for the first item in this proposal
        detail = detail_map.get(p.pkPropasalId)
        machine_name = machine_map.get(detail.fkMachineId, 'N/A') if detail else 'N/A'
        model_name = model_map.get(detail.fkmModelid, 'N/A') if detail else 'N/A'
        width_val = str(detail.fkWidthId) if detail and detail.fkWidthId else 'N/A'
        
        result.append({
            "pkPropasalId": p.pkPropasalId,
            "vpropasalno": p.propasalNo,
            "dPropasalDate": p.propasalDt.isoformat() if p.propasalDt else None,
            "vRemarks": p.remarks,
            "machine": machine_name,
            "model": model_name,
            "width": width_val,
            "supplier": {"vSupplierName": supplier_name},
            "fkSupplierId": p.fkSupplierId,
            "pkPropasalDtlId": detail.pkPropasalDtlId if detail else None,
            "Rate": detail.Rate if detail else "0",
            "whatsapp_status": wa_statuses.get(p.pkPropasalId)
        })
    return success_response(data={"items": result, "totalRecords": total_count})

@router.get("/{proposal_id}", response_model=StandardResponse[dict], responses={
    200: {"content": {"application/json": {"example": {"success": True, "message": "Success", "data": {"id": 1}}}}},
    404: {"content": {"application/json": {"example": {"success": False, "message": "Invalid Proposal ID", "errors": []}}}}
})
def get_proposal_details(proposal_id: int, service: ProposalService = Depends(get_proposal_service)):
    """Get Proposal Details"""
    return success_response(data={})

@router.get("/{proposal_id}/items", response_model=StandardResponse[list])
def get_proposal_items(proposal_id: int, service: ProposalService = Depends(get_proposal_service)):
    """Get Proposal Items"""
    return success_response(data=[])

@router.get("/{proposal_id}/history", response_model=StandardResponse[list])
def get_proposal_history(proposal_id: int):
    """Get Proposal History Logs"""
    from app.db.mysql_database import MySQLSessionLocal
    from app.models.history_log import HistoryLog
    mysql_db = MySQLSessionLocal()
    try:
        logs = mysql_db.query(HistoryLog).filter(HistoryLog.proposal_id == proposal_id).order_by(HistoryLog.timestamp.desc()).all()
        result = [{"id": l.id, "action_type": l.action_type, "buyer_name": l.buyer_name, "old_value": l.old_value, "new_value": l.new_value, "created_at": l.timestamp.isoformat() if l.timestamp else None} for l in logs]
        return success_response(data=result)
    finally:
        mysql_db.close()

class AssignBuyersRequest(BaseModel):
    buyer_ids: list[int]

@router.put("/{proposal_id}/buyers", response_model=StandardResponse[dict], responses={
    404: {"content": {"application/json": {"example": {"success": False, "message": "Invalid Buyer", "errors": []}}}}
})
def assign_buyers(
    proposal_id: int, 
    req: AssignBuyersRequest = Body(..., example={"buyer_ids": [1, 2, 3]}),
    service: ProposalService = Depends(get_proposal_service)
):
    """Assign Buyers"""
    return success_response(data={})

class UpdateRateRequest(BaseModel):
    rate: str

@router.put("/details/{proposal_detail_id}/rate", response_model=StandardResponse[dict], responses={
    400: {"content": {"application/json": {"example": {"success": False, "message": "Invalid Rate", "errors": []}}}}
})
def update_rate(
    proposal_detail_id: int, 
    req: UpdateRateRequest = Body(..., example={"rate": "25000"}),
    service: ProposalService = Depends(get_proposal_service)
):
    """Update Rate"""
    success = service.update_rate(proposal_detail_id, req.rate)
    if success:
        return success_response(data={"message": "Rate updated successfully"})
    raise HTTPException(status_code=404, detail="Proposal Detail not found")

@router.put("/{proposal_id}/waiting-list", response_model=StandardResponse[dict])
def waiting_list(proposal_id: int, service: ProposalService = Depends(get_proposal_service)):
    """Waiting List"""
    return success_response(data={})

@router.get("/{proposal_id}/summary", response_model=StandardResponse[dict])
def proposal_summary(proposal_id: int, service: ProposalService = Depends(get_proposal_service)):
    """Proposal Summary"""
    return success_response(data={})


from fastapi.responses import StreamingResponse
from app.services.pdf_service import PdfService
@router.get("/{proposal_id}/pdf")
def download_proposal_pdf(proposal_id: int, service: ProposalService = Depends(get_proposal_service)):
    """Download Proposal PDF"""
    proposal = service.proposal_repo.get_by_id(proposal_id)
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    pdf_buffer = PdfService.generate_proposal_pdf(proposal)
    return StreamingResponse(pdf_buffer, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=Proposal_{proposal_id}.pdf"})

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.responses import StandardResponse, success_response
from app.api.deps import get_db
from app.models.machine_model import MachineModel

router = APIRouter(tags=["Machines"])

@router.get("/api/machines", response_model=StandardResponse[list])
def get_machines(db: Session = Depends(get_db)):
    """Get all machines"""
    return success_response(data=[])

@router.get("/api/models", response_model=StandardResponse[list])
def get_models(supplier_id: int = None, db: Session = Depends(get_db)):
    """Get all machine models or filter by supplier"""
    if supplier_id:
        from app.models.proposal import Proposal
        from app.models.proposal_detail import ProposalDetail
        
        models = db.query(MachineModel.mModelId, MachineModel.modelName)\
            .join(ProposalDetail, ProposalDetail.fkmModelid == MachineModel.mModelId)\
            .join(Proposal, Proposal.pkPropasalId == ProposalDetail.fkPropasalId)\
            .filter(Proposal.fkSupplierId == supplier_id)\
            .distinct()\
            .all()
    else:
        models = db.query(MachineModel.mModelId, MachineModel.modelName).all()
        
    return success_response(data=[{"mModelId": m.mModelId, "modelName": m.modelName} for m in models])

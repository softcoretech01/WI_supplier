from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.repositories.pending_work_repository import PendingWorkRepository
from app.api.responses import StandardResponse, success_response

router = APIRouter(prefix="/api/waiting-list", tags=["Waiting List"])

@router.get("", response_model=StandardResponse[list])
def get_waiting_list(
    supplier_id: int = Query(..., description="Filter by supplier ID"),
    buyer_id: int = Query(None, description="Optional: filter by buyer ID"),
    db: Session = Depends(get_db)
):
    """Get waiting list (tPendingWork) records for a supplier."""
    repo = PendingWorkRepository(db)
    records = repo.get_by_supplier_and_buyer(supplier_id, buyer_id)
    result = []
    for r in records:
        result.append({
            "id": r.pkPendWorkid,
            "task": r.pendingWork or "",
            "status": r.Status or ("Done" if r.bComplete else "Open"),
            "workDate": r.WorkDate or "",
            "dueDate": r.DueDateCompletion or "",
            "dateOfCompletion": r.DateOfCompletion or "",
            "assignTo": r.AssignTo or "",
            "createdAt": r.CreateDt.isoformat() if r.CreateDt else None,
            "isComplete": bool(r.bComplete),
        })
    return success_response(data=result)

from fastapi import APIRouter, Depends
from typing import List, Optional
from app.schemas.buyer import BuyerResponse
from app.services.buyer_service import BuyerService
from app.api.deps import get_buyer_service
from app.api.responses import StandardResponse, success_response

router = APIRouter(prefix="/api/buyers", tags=["Buyers"])

@router.get("", response_model=StandardResponse[List[BuyerResponse]])
def get_buyers(supplier_id: Optional[int] = None, service: BuyerService = Depends(get_buyer_service)):
    """Get all buyers, optionally filtered by supplier"""
    buyers = service.get_all(supplier_id=supplier_id)
    return success_response(data=[BuyerResponse.model_validate(b).model_dump() for b in buyers])

@router.get("/{id}", response_model=StandardResponse[BuyerResponse])
def get_buyer(id: int, service: BuyerService = Depends(get_buyer_service)):
    """Get buyer by ID"""
    return success_response(data={})

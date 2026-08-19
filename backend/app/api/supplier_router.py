from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.schemas.supplier import SupplierResponse
from app.services.supplier_service import SupplierService
from app.api.deps import get_supplier_service
from app.api.responses import StandardResponse, success_response

router = APIRouter(prefix="/api/suppliers", tags=["Suppliers"])

@router.get("", response_model=StandardResponse[List[SupplierResponse]])
def get_suppliers(service: SupplierService = Depends(get_supplier_service)):
    """Get all suppliers"""
    results = service.repo.get_all()
    return success_response(data=[{"SupplierId": r.SupplierId, "sName": r.sName} for r in results])

@router.get("/{id}", response_model=StandardResponse[SupplierResponse])
def get_supplier(id: int, service: SupplierService = Depends(get_supplier_service)):
    """Get supplier by ID"""
    return success_response(data={})

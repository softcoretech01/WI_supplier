"""
Service Layer
Responsible ONLY for business logic.
Repositories are injected. No HTTP or FastAPI dependencies.
"""
from app.repositories.supplier_repository import SupplierRepository

class SupplierService:
    def __init__(self, repo: SupplierRepository):
        self.repo = repo


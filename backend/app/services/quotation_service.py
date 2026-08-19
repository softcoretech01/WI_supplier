"""
Service Layer
Responsible ONLY for business logic.
Repositories are injected. No HTTP or FastAPI dependencies.
"""
from app.repositories.quotation_repository import QuotationRepository

class QuotationService:
    def __init__(self, repo: QuotationRepository):
        self.repo = repo


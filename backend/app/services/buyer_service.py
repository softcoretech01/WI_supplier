from app.repositories.buyer_repository import BuyerRepository

class BuyerService:
    def __init__(self, repo: BuyerRepository):
        self.repo = repo

    def get_all(self, supplier_id: int = None):
        return self.repo.get_all(supplier_id=supplier_id)


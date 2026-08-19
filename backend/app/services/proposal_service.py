from app.repositories.proposal_repository import ProposalRepository
from app.repositories.supplier_repository import SupplierRepository
from app.repositories.machine_repository import MachineRepository
from app.repositories.buyer_repository import BuyerRepository

class ProposalService:
    def __init__(self, 
                 proposal_repo: ProposalRepository,
                 supplier_repo: SupplierRepository,
                 machine_repo: MachineRepository,
                 buyer_repo: BuyerRepository):
        self.proposal_repo = proposal_repo
        self.supplier_repo = supplier_repo
        self.machine_repo = machine_repo
        self.buyer_repo = buyer_repo

    def search_proposals(self, supplier_id=None, model_id=None, from_date=None, to_date=None, first=0, rows=10):
        """Search proposals filtering by supplier, model, and date range."""
        query_kwargs = {}
        if supplier_id:
            query_kwargs['fkSupplierId'] = supplier_id
            
        parsed_from = from_date[:10] if from_date else None
        parsed_to = to_date[:10] if to_date else None
        
        return self.proposal_repo.search(
            first=first, rows=rows, 
            from_date=parsed_from, to_date=parsed_to, 
            **query_kwargs
        )

    def get_proposal(self, proposal_id: int):
        """Load Proposal Details, Items, Buyers, Machines, and Machine Models"""
        return self.proposal_repo.get_by_id(proposal_id)

    def assign_buyers(self, proposal_id: int, buyer_ids: list[int]):
        """Assign buyers to a proposal (creates entries in tBuyerEnquiry or relevant table)"""
        pass

    def update_rate(self, detail_id: int, rate: str):
        """Update Proposal Rate in tSupplierPropasalDtl"""
        return self.proposal_repo.update_rate(detail_id, rate)

    def save_waiting_list(self, proposal_id: int, details: dict):
        """Save proposal to waiting list (tPendingWork)"""
        pass

    def generate_proposal_summary(self, proposal_id: int):
        """Generate a business summary of the proposal"""
        pass


from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.pending_work import PendingWork

class PendingWorkRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_supplier(self, supplier_id: int, limit: int = 50):
        """Get all active pending work records for a supplier, newest first."""
        return (
            self.db.query(PendingWork)
            .filter(
                PendingWork.fksupplierid == supplier_id,
                PendingWork.bactive == True
            )
            .order_by(desc(PendingWork.CreateDt))
            .limit(limit)
            .all()
        )

    def get_by_buyer(self, buyer_id: int, limit: int = 50):
        """Get all active pending work records for a buyer, newest first."""
        return (
            self.db.query(PendingWork)
            .filter(
                PendingWork.fkbuyerid == buyer_id,
                PendingWork.bactive == True
            )
            .order_by(desc(PendingWork.CreateDt))
            .limit(limit)
            .all()
        )

    def get_by_supplier_and_buyer(self, supplier_id: int, buyer_id: int = None, limit: int = 100):
        """Get pending work filtered by supplier (and optionally buyer)."""
        query = self.db.query(PendingWork).filter(
            PendingWork.fksupplierid == supplier_id,
            PendingWork.bactive == True
        )
        if buyer_id:
            query = query.filter(PendingWork.fkbuyerid == buyer_id)
        return query.order_by(desc(PendingWork.CreateDt)).limit(limit).all()

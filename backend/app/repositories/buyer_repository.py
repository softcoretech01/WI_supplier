"""
Repository Layer
Responsible ONLY for database interactions using SQLAlchemy Session.
Contains no business logic.
"""

from sqlalchemy.orm import Session
from app.models.buyer import Buyer

class BuyerRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self, supplier_id: int = None):
        # We can implement specific filtering logic based on supplier_id later if needed
        # For now, return top active buyers so the waiting list is not empty
        return self.db.query(Buyer).filter(Buyer.bActive == True).limit(50).all()

    def get_by_id(self, id: int):
        # We use a generic approach here. In reality, pass the specific PK name.
        # e.g., self.db.query(Buyer).filter(Buyer.Id == id).first()
        pass

    def search(self, **kwargs):
        query = self.db.query(Buyer)
        for key, value in kwargs.items():
            query = query.filter(getattr(Buyer, key) == value)
        return query.all()

    def filter(self, *criterion):
        return self.db.query(Buyer).filter(*criterion).all()

    def update(self, db_obj: Buyer, obj_in: dict):
        for field, value in obj_in.items():
            setattr(db_obj, field, value)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj


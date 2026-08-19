"""
Repository Layer
Responsible ONLY for database interactions using SQLAlchemy Session.
Contains no business logic.
"""

from sqlalchemy.orm import Session
from app.models.quotation import Quotation

class QuotationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self):
        return self.db.query(Quotation).all()

    def get_by_id(self, id: int):
        # We use a generic approach here. In reality, pass the specific PK name.
        # e.g., self.db.query(Quotation).filter(Quotation.Id == id).first()
        pass

    def search(self, **kwargs):
        query = self.db.query(Quotation)
        for key, value in kwargs.items():
            query = query.filter(getattr(Quotation, key) == value)
        return query.all()

    def filter(self, *criterion):
        return self.db.query(Quotation).filter(*criterion).all()

    def update(self, db_obj: Quotation, obj_in: dict):
        for field, value in obj_in.items():
            setattr(db_obj, field, value)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj


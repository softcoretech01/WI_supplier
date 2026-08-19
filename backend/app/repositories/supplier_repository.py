"""
Repository Layer
Responsible ONLY for database interactions using SQLAlchemy Session.
Contains no business logic.
"""

from sqlalchemy.orm import Session
from app.models.supplier import Supplier

class SupplierRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self):
        from sqlalchemy import asc
        return (
            self.db.query(Supplier.SupplierId, Supplier.sName)
            .filter(Supplier.bActive == True)
            .order_by(asc(Supplier.sName))
            .all()
        )

    def get_by_id(self, id: int):
        return self.db.query(Supplier).filter(Supplier.SupplierId == id).first()

    def search(self, **kwargs):
        query = self.db.query(Supplier)
        for key, value in kwargs.items():
            query = query.filter(getattr(Supplier, key) == value)
        return query.all()

    def filter(self, *criterion):
        return self.db.query(Supplier).filter(*criterion).all()

    def update(self, db_obj: Supplier, obj_in: dict):
        for field, value in obj_in.items():
            setattr(db_obj, field, value)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj



from sqlalchemy.orm import Session
from app.models.machine import Machine

class MachineRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self):
        return self.db.query(Machine).all()

    def get_by_id(self, id: int):
        # We use a generic approach here. In reality, pass the specific PK name.
        # e.g., self.db.query(Machine).filter(Machine.Id == id).first()
        pass

    def search(self, **kwargs):
        query = self.db.query(Machine)
        for key, value in kwargs.items():
            query = query.filter(getattr(Machine, key) == value)
        return query.all()

    def filter(self, *criterion):
        return self.db.query(Machine).filter(*criterion).all()

    def update(self, db_obj: Machine, obj_in: dict):
        for field, value in obj_in.items():
            setattr(db_obj, field, value)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj


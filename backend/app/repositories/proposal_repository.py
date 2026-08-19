"""
Repository Layer
Responsible ONLY for database interactions using SQLAlchemy Session.
Contains no business logic.
"""
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import SQLAlchemyError
from app.models.proposal import Proposal

class ProposalRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self):
        return self.db.query(Proposal).all()

    def get_by_id(self, id: int):
        # We use joinedload to prevent N+1 query problem by eager loading relationships if they were mapped
        return self.db.query(Proposal).filter(Proposal.pkPropasalId == id).first()

    def search(self, first=0, rows=10, from_date=None, to_date=None, **kwargs):
        from sqlalchemy import func
        
        query = self.db.query(Proposal)
        for key, value in kwargs.items():
            if value is not None:
                query = query.filter(getattr(Proposal, key) == value)
            
        if from_date:
            query = query.filter(Proposal.propasalDt >= from_date)
        if to_date:
            query = query.filter(Proposal.propasalDt <= to_date)
        
        items = query.order_by(Proposal.pkPropasalId.desc()).offset(first).limit(rows).all()
        
        if first == 0 and len(items) < rows:
            total_count = len(items)
        else:
            count_query = self.db.query(func.count(Proposal.pkPropasalId))
            for key, value in kwargs.items():
                if value is not None:
                    count_query = count_query.filter(getattr(Proposal, key) == value)
            if from_date:
                count_query = count_query.filter(Proposal.propasalDt >= from_date)
            if to_date:
                count_query = count_query.filter(Proposal.propasalDt <= to_date)
            total_count = count_query.scalar() or 0
            
        return items, total_count

    def filter(self, *criterion):
        return self.db.query(Proposal).filter(*criterion).all()

    def update(self, db_obj: Proposal, obj_in: dict):
        try:
            for field, value in obj_in.items():
                setattr(db_obj, field, value)
            self.db.add(db_obj)
            self.db.commit()
            self.db.refresh(db_obj)
            return db_obj
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e

    def update_rate(self, detail_id: int, rate: str):
        from app.models.proposal_detail import ProposalDetail
        from app.db.mysql_database import MySQLSessionLocal
        from app.models.history_log import HistoryLog
        try:
            detail = self.db.query(ProposalDetail).filter(ProposalDetail.pkPropasalDtlId == detail_id).first()
            if detail:
                old_rate = str(detail.Rate) if detail.Rate else "0"
                detail.Rate = rate
                self.db.commit()
                
                # Log to MySQL
                mysql_db = MySQLSessionLocal()
                try:
                    log_entry = HistoryLog(
                        proposal_id=detail.fkPropasalId,
                        action_type='amount_change',
                        old_value=old_rate,
                        new_value=str(rate)
                    )
                    mysql_db.add(log_entry)
                    mysql_db.commit()
                except Exception as ex:
                    print("Error logging to MySQL:", ex)
                finally:
                    mysql_db.close()
                    
                return True
            return False
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e

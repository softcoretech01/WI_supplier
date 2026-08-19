from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from app.db.mysql_database import MySQLBase

class HistoryLog(MySQLBase):
    __tablename__ = 'history_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    proposal_id = Column(Integer, nullable=False, index=True)
    action_type = Column(String(50), nullable=False) # e.g., 'amount_change', 'whatsapp_sent'
    buyer_name = Column(String(255), nullable=True)
    old_value = Column(String(255), nullable=True)
    new_value = Column(String(255), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

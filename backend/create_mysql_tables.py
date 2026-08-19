from app.db.mysql_database import mysql_engine, MySQLBase
from app.models.history_log import HistoryLog

if __name__ == "__main__":
    print("Creating MySQL tables...")
    MySQLBase.metadata.create_all(bind=mysql_engine)
    print("Done!")

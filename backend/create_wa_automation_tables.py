"""
Provision the WhatsApp automation application tables in the MySQL EtexHistory
database and seed the default questionnaire.

Additive and idempotent: `create_all` only creates missing tables and never
touches the ERP (EtexLive). Run once after deploying this feature:

    python create_wa_automation_tables.py
"""
from app.db.mysql_database import mysql_engine, MySQLSessionLocal, MySQLBase
# Import models so they register on MySQLBase.metadata
from app.models import history_log  # noqa: F401  (existing table, unchanged)
from app.models import wa_automation  # noqa: F401
from app.whatsapp_automation.questionnaire import seed_default_questions


if __name__ == "__main__":
    print("Creating WhatsApp automation tables in MySQL (EtexHistory)...")
    MySQLBase.metadata.create_all(bind=mysql_engine)
    print("Tables ready.")

    session = MySQLSessionLocal()
    try:
        inserted = seed_default_questions(session)
        print(f"Seeded {inserted} default questions." if inserted
              else "Questions already present — no seed needed.")
    finally:
        session.close()
    print("Done!")

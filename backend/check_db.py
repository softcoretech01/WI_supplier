import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.db.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    tables = [row[0] for row in db.execute(text("SELECT name FROM sys.tables")).fetchall()]
    print('Tables:', tables)
    for t in tables:
        if 'buyer' in t.lower() or 'enquiry' in t.lower() or 'assign' in t.lower() or 'wait' in t.lower() or 'pending' in t.lower():
            print(f'Matching table: {t}')
            cols = [row[0] for row in db.execute(text(f"SELECT name FROM sys.columns WHERE object_id = OBJECT_ID('{t}')")).fetchall()]
            print(f'  Columns: {cols}')
except Exception as e:
    print('Error:', e)
finally:
    db.close()

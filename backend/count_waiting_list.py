import os
import sys

# Add the project root to sys.path so we can import app modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    result = db.execute(text("SELECT COUNT(*) FROM tPendingWork"))
    count = result.scalar()
    print(f"Total records in tPendingWork: {count}")
    
    # Also check if there's any active ones
    result_active = db.execute(text("SELECT COUNT(*) FROM tPendingWork WHERE bactive = 1"))
    count_active = result_active.scalar()
    print(f"Total active records in tPendingWork: {count_active}")
except Exception as e:
    print(f"Error: {e}")
finally:
    db.close()

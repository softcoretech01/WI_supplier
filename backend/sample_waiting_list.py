import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.db.database import SessionLocal
from sqlalchemy import text
import random

db = SessionLocal()
try:
    # Get 3 random supplier IDs that have waiting list entries
    supplier_query = text("""
        SELECT TOP 3 fksupplierid 
        FROM (
            SELECT DISTINCT fksupplierid 
            FROM tPendingWork 
            WHERE fksupplierid IS NOT NULL AND bactive = 1
        ) as DistinctSuppliers
        ORDER BY NEWID()
    """)
    suppliers = [row[0] for row in db.execute(supplier_query)]
    
    print(f"Selected Supplier IDs: {suppliers}\n")
    
    for sid in suppliers:
        print(f"--- Waiting List for Supplier ID {sid} ---")
        
        # Get 2 tasks for this supplier to show as an example
        tasks_query = text("""
            SELECT TOP 2 pkPendWorkid, pendingWork, CreateDt, Status, AssignTo
            FROM tPendingWork 
            WHERE fksupplierid = :sid AND bactive = 1
            ORDER BY CreateDt DESC
        """)
        
        tasks = db.execute(tasks_query, {"sid": sid}).fetchall()
        
        if not tasks:
            print("  No active tasks found.\n")
        
        for task in tasks:
            print(f"  [Task ID {task[0]}] (Created: {task[2]})")
            print(f"  Task: {task[1][:100]}..." if task[1] and len(task[1]) > 100 else f"  Task: {task[1]}")
            print(f"  Status: {task[3]} | Assigned To: {task[4]}")
            print()
            
except Exception as e:
    print(f"Error: {e}")
finally:
    db.close()

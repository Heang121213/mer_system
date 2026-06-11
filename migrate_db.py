import sqlite3
import os

# Delete old database and recreate (simpler approach)
db_path = 'instance/parents.db'

if os.path.exists(db_path):
    os.remove(db_path)
    print(f"Deleted old database: {db_path}")
    print("Please restart the application to create a new database with all columns.")
else:
    print("Database not found.")

print("\nRun 'python app.py' to start the application with a fresh database.")
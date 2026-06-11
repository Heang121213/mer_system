#!/usr/bin/env python
import os
import sys
import shutil

print("=" * 60)
print("COMPLETE DATABASE RESET")
print("=" * 60)

# 1. Delete database
db_path = 'instance/parents.db'
if os.path.exists(db_path):
    os.remove(db_path)
    print("✓ Deleted database")
else:
    print("! No database found")

# 2. Delete pycache folders
for root, dirs, files in os.walk('.'):
    if '__pycache__' in dirs:
        cache_path = os.path.join(root, '__pycache__')
        shutil.rmtree(cache_path)
        print(f"✓ Deleted {cache_path}")

# 3. Delete migrations if any
if os.path.exists('migrations'):
    shutil.rmtree('migrations')
    print("✓ Deleted migrations folder")

print("\n" + "=" * 60)
print("RESET COMPLETE!")
print("Now run: python app.py")
print("=" * 60)
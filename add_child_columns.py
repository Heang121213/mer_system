# save as add_child_columns.py
import sqlite3

conn = sqlite3.connect('instance/parents.db')
cursor = conn.cursor()

# Get existing columns
cursor.execute("PRAGMA table_info(child)")
existing_columns = [col[1] for col in cursor.fetchall()]

# Define all required columns for Child table
all_columns = [
    'age_0_5_no_dis_total', 'age_0_5_no_dis_female', 'age_0_5_no_dis_male',
    'age_0_5_w_dis_total', 'age_0_5_w_dis_female', 'age_0_5_w_dis_male',
    'age_6_12_no_dis_total', 'age_6_12_no_dis_female', 'age_6_12_no_dis_male',
    'age_6_12_w_dis_total', 'age_6_12_w_dis_female', 'age_6_12_w_dis_male',
    'age_13_18_no_dis_total', 'age_13_18_no_dis_female', 'age_13_18_no_dis_male',
    'age_13_18_w_dis_total', 'age_13_18_w_dis_female', 'age_13_18_w_dis_male',
    'rel_0_5_no_dis_total', 'rel_0_5_no_dis_female', 'rel_0_5_no_dis_male',
    'rel_0_5_w_dis_total', 'rel_0_5_w_dis_female', 'rel_0_5_w_dis_male',
    'rel_6_12_no_dis_total', 'rel_6_12_no_dis_female', 'rel_6_12_no_dis_male',
    'rel_6_12_w_dis_total', 'rel_6_12_w_dis_female', 'rel_6_12_w_dis_male',
    'rel_13_18_no_dis_total', 'rel_13_18_no_dis_female', 'rel_13_18_no_dis_male',
    'rel_13_18_w_dis_total', 'rel_13_18_w_dis_female', 'rel_13_18_w_dis_male'
]

# Add missing columns
for col in all_columns:
    if col not in existing_columns:
        try:
            cursor.execute(f"ALTER TABLE child ADD COLUMN {col} INTEGER DEFAULT 0")
            print(f"Added column: {col}")
        except sqlite3.OperationalError as e:
            print(f"Could not add {col}: {e}")

# Add updated_at column if missing
if 'updated_at' not in existing_columns:
    try:
        cursor.execute("ALTER TABLE child ADD COLUMN updated_at TIMESTAMP")
        print("Added column: updated_at")
    except:
        pass

conn.commit()
conn.close()
print("\nMigration complete! Restart the application.")
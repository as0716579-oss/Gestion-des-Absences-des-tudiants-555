import sqlite3
import os

db_path = "instance/local_test.db"
if not os.path.exists(db_path):
    print(f"Error: {db_path} does not exist.")
else:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("--- Users Table Columns ---")
    cursor.execute("PRAGMA table_info(users)")
    columns = cursor.fetchall()
    for col in columns:
        print(f"ID: {col[0]}, Name: {col[1]}, Type: {col[2]}, Nullable: {col[3]}")
    
    print("\n--- Student Table Columns ---")
    cursor.execute("PRAGMA table_info(students)")
    columns = cursor.fetchall()
    for col in columns:
        print(f"ID: {col[0]}, Name: {col[1]}, Type: {col[2]}, Nullable: {col[3]}")

    print("\n--- Teacher Table Columns ---")
    cursor.execute("PRAGMA table_info(teachers)")
    columns = cursor.fetchall()
    for col in columns:
        print(f"ID: {col[0]}, Name: {col[1]}, Type: {col[2]}, Nullable: {col[3]}")

    conn.close()

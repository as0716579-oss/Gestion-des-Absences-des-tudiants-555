import sqlite3
import os

DB_PATH = 'instance/local_test.db'

def apply_migration():
    if not os.path.exists(DB_PATH):
        print(f"Error: Database {DB_PATH} not found.")
        return False
        
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Create grade_objections table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS grade_objections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            exam_field VARCHAR(50) NOT NULL,
            reason TEXT,
            status VARCHAR(20) DEFAULT 'pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES users (id),
            FOREIGN KEY (teacher_id) REFERENCES users (id)
        )
        ''')
        
        conn.commit()
        print("Migration applied successfully: Created grade_objections table.")
        return True
    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
        return False
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    apply_migration()

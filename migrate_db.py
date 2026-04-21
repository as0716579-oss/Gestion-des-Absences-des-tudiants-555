import sqlite3

def migrate():
    conn = sqlite3.connect('instance/local_test.db')
    cursor = conn.cursor()
    
    try:
        # Add recovery_email to users
        cursor.execute("ALTER TABLE users ADD COLUMN recovery_email TEXT")
        print("Added recovery_email to users")
    except sqlite3.OperationalError:
        print("recovery_email already exists in users")
        
    try:
        # Add grade to teachers
        cursor.execute("ALTER TABLE teachers ADD COLUMN grade TEXT")
        print("Added grade to teachers")
    except sqlite3.OperationalError:
        print("grade already exists in teachers")
        
    try:
        # Add national_id to students
        cursor.execute("ALTER TABLE students ADD COLUMN national_id TEXT")
        print("Added national_id to students")
    except sqlite3.OperationalError:
        print("national_id already exists in students")
        
    conn.commit()
    conn.close()
    print("Migration finished.")

if __name__ == "__main__":
    migrate()

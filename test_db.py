import pymysql
import os
from dotenv import load_dotenv

load_dotenv()

host = os.getenv('DB_HOST', 'localhost')
user = os.getenv('DB_USER', 'root')
password = os.getenv('DB_PASS', '')
db_name = os.getenv('DB_NAME', 'lycee_imam_malik')

print(f"Attempting to connect to {host} as {user}...")

try:
    # Try connecting without DB first to see if server is up
    conn = pymysql.connect(host=host, user=user, password=password)
    print("✅ Server connection established.")
    
    try:
        conn.select_db(db_name)
        print(f"✅ Database '{db_name}' selected successfully.")
    except Exception as e:
        print(f"❌ Database '{db_name}' not found. Did you import schema.sql?")
    
    conn.close()
except Exception as e:
    print(f"❌ Connection Failed: {e}")
    print("\nTroubleshooting tips:")
    print("1. Is MySQL running on port 3306?")
    print("2. Try using '127.0.0.1' instead of 'localhost'")
    print("3. Check if 'root' user has a password.")

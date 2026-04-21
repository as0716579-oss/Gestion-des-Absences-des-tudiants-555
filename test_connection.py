import pymysql
import os
from dotenv import load_dotenv

load_dotenv()

host = os.getenv('DB_HOST', '127.0.0.1')
port = int(os.getenv('DB_PORT', '8080'))
user = os.getenv('DB_USER', 'root')
password = os.getenv('DB_PASS', '')
db_name = os.getenv('DB_NAME', 'lycee_imam_malik')

print(f"Attempting to connect to {host}:{port} as {user}...")

try:
    # Connect to MySQL server
    conn = pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        connect_timeout=5
    )
    print("✅ Successfully connected to MySQL server!")
    
    with conn.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
        print(f"✅ Database '{db_name}' is ready.")
        
    conn.select_db(db_name)
    print("✅ Connection fully established.")
    conn.close()
except Exception as e:
    print(f"❌ Connection Failed: {e}")

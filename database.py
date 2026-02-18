import pymysql
from pymysql.cursors import DictCursor
import os
from dotenv import load_dotenv
import time

load_dotenv()

class Database:
    def __init__(self):
        self.connection = None
        self.max_retries = 3
        self.retry_delay = 1  # seconds
        self.connect()

    def connect(self):
        retry_count = 0
        while retry_count < self.max_retries:
            try:
                if self.connection is None or not self.connection.open:
                    self.connection = pymysql.connect(
                        host=os.getenv('DB_HOST', 'localhost'),
                        user=os.getenv('DB_USER', 'admin'),
                        password=os.getenv('DB_PASSWORD'),
                        database=os.getenv('DB_NAME', 'menocare'),
                        cursorclass=DictCursor,
                        charset='utf8mb4',
                        connect_timeout=5,
                        read_timeout=30,
                        write_timeout=30,
                        autocommit=True,
                        client_flag=pymysql.constants.CLIENT.MULTI_STATEMENTS
                    )
                    # Test the connection
                    with self.connection.cursor() as cursor:
                        cursor.execute("SELECT 1")
                    return
            except pymysql.Error as e:
                print(f"Database connection error: {e}")
                retry_count += 1
                if retry_count == self.max_retries:
                    print(f"Failed to connect to database after {self.max_retries} attempts: {e}")
                    raise
                print(f"Database connection attempt {retry_count} failed. Retrying in {self.retry_delay} seconds...")
                time.sleep(self.retry_delay)

    def execute_query(self, query, params=None):
        max_attempts = 2
        attempt = 0
        
        while attempt < max_attempts:
            try:
                if not self.connection or not self.connection.open:
                    self.connect()
                    
                with self.connection.cursor() as cursor:
                    cursor.execute(query, params or ())
                    if not query.strip().upper().startswith('SELECT'):
                        self.connection.commit()
                    return cursor.lastrowid
            except (pymysql.Error, pymysql.OperationalError) as e:
                print(f"Error executing query: {e}")
                attempt += 1
                if attempt == max_attempts:
                    self.connection.rollback()
                    raise
                self.connect()  # Try to reconnect before the next attempt

    def fetch_one(self, query, params=None):
        try:
            if not self.connection or not self.connection.open:
                self.connect()
                
            with self.connection.cursor() as cursor:
                cursor.execute(query, params or ())
                return cursor.fetchone()
        except pymysql.Error as e:
            print(f"Error fetching one record: {e}")
            raise

    def fetch_all(self, query, params=None):
        try:
            if not self.connection or not self.connection.open:
                self.connect()
                
            with self.connection.cursor() as cursor:
                cursor.execute(query, params or ())
                return cursor.fetchall()
        except pymysql.Error as e:
            print(f"Error fetching all records: {e}")
            raise

    def close(self):
        if self.connection:
            self.connection.close()
            self.connection = None

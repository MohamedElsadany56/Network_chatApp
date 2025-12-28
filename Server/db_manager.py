import sqlite3
import hashlib
import logging
import os
from datetime import datetime
from typing import Tuple, List, Optional

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DBManager:
    def __init__(self, db_name: str = 'chat_database.db'):
        self.db_name = db_name
        self.init_database()

    def _get_connection(self) -> sqlite3.Connection:
        """Create a database connection."""
        return sqlite3.connect(self.db_name, check_same_thread=False)

    def init_database(self) -> None:
        """Initialize database with required tables."""
        logging.info(f"Initializing database at {os.path.abspath(self.db_name)}")
        
        create_users_table = '''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        '''
        
        create_messages_table = '''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                receiver TEXT NOT NULL,
                message TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        '''

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(create_users_table)
                cursor.execute(create_messages_table)
                conn.commit()
        except sqlite3.Error as e:
            logging.error(f"Database initialization error: {e}")

    def hash_password(self, password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()

    def register_user(self, username: str, password: str) -> Tuple[bool, str]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT username FROM users WHERE username = ?', (username,))
                if cursor.fetchone():
                    return False, "Username already exists"
                
                password_hash = self.hash_password(password)
                created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                cursor.execute(
                    'INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)',
                    (username, password_hash, created_at)
                )
                conn.commit()
                logging.info(f"User '{username}' registered successfully")
                return True, "Registration successful"

        except sqlite3.Error as e:
            logging.error(f"Registration DB error: {e}")
            return False, "Database error during registration"

    def authenticate_user(self, username: str, password: str) -> Tuple[bool, str]:
        try:
            password_hash = self.hash_password(password)
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'SELECT username FROM users WHERE username = ? AND password_hash = ?',
                    (username, password_hash)
                )
                user = cursor.fetchone()
                
            if user:
                logging.info(f"User '{username}' logged in successfully")
                return True, "Login successful"
            else:
                return False, "Invalid username or password"

        except sqlite3.Error as e:
            logging.error(f"Authentication DB error: {e}")
            return False, "Database error during login"

    def save_message(self, sender: str, receiver: str, message: str, timestamp: str) -> None:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'INSERT INTO messages (sender, receiver, message, timestamp) VALUES (?, ?, ?, ?)',
                    (sender, receiver, message, timestamp)
                )
                conn.commit()
        except sqlite3.Error as e:
            logging.error(f"Error saving message: {e}")

    def get_previous_messages(self, username: str) -> List[Tuple[str, str, str, str]]:
        try:
            query = '''
                SELECT sender, receiver, message, timestamp 
                FROM messages 
                WHERE receiver = ? OR sender = ? OR receiver = "ALL" 
                ORDER BY id
            '''
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, (username, username))
                return cursor.fetchall()
        except sqlite3.Error as e:
            logging.error(f"Error retrieving messages: {e}")
            return []
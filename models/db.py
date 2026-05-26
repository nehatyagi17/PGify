import mysql.connector
from config import Config

def get_db_connection():
    """Returns a new MySQL connection"""
    try:
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB
        )
        return conn
    except mysql.connector.Error as err:
        print(f"Error connecting to MySQL Database: {err}")
        return None

def get_cursor(conn):
    """Returns a dictionary cursor from the connection"""
    if conn:
        return conn.cursor(dictionary=True)
    return None

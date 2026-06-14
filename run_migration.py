import mysql.connector
from config import Config

def run_migration():
    print("Connecting to database...")
    try:
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB
        )
        cursor = conn.cursor()
        print("Connected successfully!")
    except mysql.connector.Error as err:
        print(f"Error connecting: {err}")
        print("Please check that your MySQL server is running and the password in your .env file is correct.")
        return

    # Add sentiment column if it doesn't exist
    try:
        cursor.execute("SHOW COLUMNS FROM reviews LIKE 'sentiment'")
        col = cursor.fetchone()
        if not col:
            print("Adding 'sentiment' column to 'reviews' table...")
            cursor.execute("ALTER TABLE reviews ADD COLUMN sentiment ENUM('positive','neutral','negative') DEFAULT 'neutral'")
            conn.commit()
            print("Successfully added sentiment column.")
        else:
            print("'sentiment' column already exists in 'reviews' table.")
    except Exception as e:
        print(f"Error adding sentiment column: {e}")

    # Recreate foreign keys with ON DELETE CASCADE
    try:
        # We need to drop existing foreign keys and add new ones with ON DELETE CASCADE.
        # Let's inspect foreign keys for each table and drop/re-add them.
        tables_fk = {
            'rooms': [
                {'col': 'pg_id', 'ref_table': 'pgs', 'ref_col': 'id'}
            ],
            'bookings': [
                {'col': 'student_id', 'ref_table': 'users', 'ref_col': 'id'},
                {'col': 'room_id', 'ref_table': 'rooms', 'ref_col': 'id'},
                {'col': 'pg_id', 'ref_table': 'pgs', 'ref_col': 'id'}
            ],
            'payments': [
                {'col': 'booking_id', 'ref_table': 'bookings', 'ref_col': 'id'},
                {'col': 'student_id', 'ref_table': 'users', 'ref_col': 'id'}
            ],
            'complaints': [
                {'col': 'student_id', 'ref_table': 'users', 'ref_col': 'id'},
                {'col': 'pg_id', 'ref_table': 'pgs', 'ref_col': 'id'}
            ],
            'reviews': [
                {'col': 'student_id', 'ref_table': 'users', 'ref_col': 'id'},
                {'col': 'pg_id', 'ref_table': 'pgs', 'ref_col': 'id'}
            ]
        }

        for table, fks in tables_fk.items():
            print(f"Migrating foreign keys for table '{table}'...")
            
            # Find existing constraint names
            cursor.execute(f"""
                SELECT CONSTRAINT_NAME 
                FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
                WHERE TABLE_SCHEMA = '{Config.MYSQL_DB}' 
                  AND TABLE_NAME = '{table}' 
                  AND REFERENCED_TABLE_NAME IS NOT NULL
            """)
            existing_constraints = [row[0] for row in cursor.fetchall()]
            
            # Drop existing constraints
            for constraint in existing_constraints:
                try:
                    cursor.execute(f"ALTER TABLE {table} DROP FOREIGN KEY {constraint}")
                    print(f"  Dropped foreign key constraint '{constraint}' from table '{table}'")
                except Exception as ex:
                    print(f"  Warning: Could not drop constraint '{constraint}': {ex}")
            
            # Add new constraints with ON DELETE CASCADE
            for fk in fks:
                # Generate a unique constraint name
                constraint_name = f"fk_{table}_{fk['col']}_cascade"
                try:
                    cursor.execute(f"""
                        ALTER TABLE {table} 
                        ADD CONSTRAINT {constraint_name} 
                        FOREIGN KEY ({fk['col']}) REFERENCES {fk['ref_table']}({fk['ref_col']}) 
                        ON DELETE CASCADE
                    """)
                    print(f"  Added cascading foreign key '{constraint_name}' ({fk['col']} -> {fk['ref_table']}({fk['ref_col']}))")
                except Exception as ex:
                    print(f"  Error adding cascading foreign key '{constraint_name}': {ex}")
            conn.commit()
            
        print("Database migration completed successfully!")
    except Exception as e:
        print(f"Migration error: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    run_migration()

"""Add production uniqueness constraints to an existing Cipher Esport database."""

import mysql.connector
from mysql.connector import Error
from cipher_esport.config import Config


def add_index(cursor, table, name, columns):
    cursor.execute("SHOW INDEX FROM " + table + " WHERE Key_name = %s", (name,))
    if cursor.fetchone() is None:
        cursor.execute(f"ALTER TABLE {table} ADD CONSTRAINT {name} UNIQUE ({columns})")
        print(f"Added {name}.")
    else:
        print(f"{name} already exists.")


connection = None
cursor = None
try:
    connection = mysql.connector.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        port=Config.DB_PORT,
    )
    cursor = connection.cursor()
    add_index(cursor, 'match_registrations', 'unique_match_user', 'match_id, user_id')
    add_index(cursor, 'event_results', 'unique_event_placement', 'event_type, event_id, rank_position')
    connection.commit()
except Error as error:
    print('Migration failed:', error)
    raise
finally:
    if cursor:
        cursor.close()
    if connection:
        connection.close()
"""
Safe migration helper: adds `is_admin` column to `users` table if missing.
Run with the same environment as the app (FLASK config env vars or update config import accordingly).
"""
import os
import mysql.connector
from mysql.connector import Error
from cipher_esport.config import Config

cfg = Config()
try:
    conn = mysql.connector.connect(
        host=cfg.DB_HOST,
        user=cfg.DB_USER,
        password=cfg.DB_PASSWORD,
        database=cfg.DB_NAME
    )
    cursor = conn.cursor()
    cursor.execute("SHOW COLUMNS FROM users LIKE 'is_admin'")
    if cursor.fetchone():
        print('is_admin column already exists.')
    else:
        print('Adding is_admin column to users table...')
        cursor.execute("ALTER TABLE users ADD COLUMN is_admin TINYINT(1) NOT NULL DEFAULT 0")
        conn.commit()
        print('Done.')
except Error as e:
    print('Migration failed:', e)
finally:
    try:
        cursor.close()
    except:
        pass
    try:
        conn.close()
    except:
        pass

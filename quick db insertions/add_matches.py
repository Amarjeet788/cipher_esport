import mysql.connector
from datetime import datetime, date, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

# Database Connection Config
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": os.getenv("PASSWORD"),  # Replace with your MySQL password
    "database": "cipher_esport"
}

def insert_daily_freefire_matches(end_date_str):
    """
    Inserts Free Fire Solo matches scheduled at 8:00 PM starting from today
    up to the given end date (YYYY-MM-DD).
    """
    try:
        # Parse end date
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        current_date = date.today()

        if current_date > end_date:
            print("Error: The end date must be today or in the future.")
            return

        # Connect to MySQL Database
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        insert_query = """
            INSERT INTO matches (
                title, game, mode, max_participants, start_date, status
            ) VALUES (%s, %s, %s, %s, %s, %s)
        """

        added_count = 0

        while current_date <= end_date:
            # Construct start datetime for 8:00 PM (20:00:00)
            match_start_time = datetime.combine(
                current_date, 
                datetime.min.time()
            ).replace(hour=20, minute=0, second=0)

            title = f"Daily Free Fire Solo - {current_date.strftime('%b %d')}"
            
            # Values for matches table
            values = (
                title,
                "FreeFire",
                "solo",
                48,                 # Standard Free Fire lobby size
                match_start_time,
                "Upcoming"
            )

            cursor.execute(insert_query, values)
            added_count += 1
            
            # Move to the next day
            current_date += timedelta(days=1)

        # Commit changes to the database
        conn.commit()
        print(f"Successfully inserted {added_count} Free Fire Solo matches up to {end_date_str}.")

    except mysql.connector.Error as err:
        print(f"Database Error: {err}")
    except ValueError:
        print("Invalid date format. Please use 'YYYY-MM-DD'.")
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

if __name__ == "__main__":
    # Specify your upper date limit here
    UPPER_DATE_LIMIT = "2026-09-6"
    
    insert_daily_freefire_matches(UPPER_DATE_LIMIT)
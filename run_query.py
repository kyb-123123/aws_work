import cx_Oracle
import os

# --- Configuration (from main.py) ---
ORACLE_USER = "pbkadmin"
ORACLE_PASSWORD = "alsudhktjrfb"
ORACLE_DSN = "43.202.23.76:1521/orcl"

def execute_query(query: str):
    """Connects to the Oracle database and executes a given query."""
    connection = None
    try:
        print("Connecting to Oracle database...")
        connection = cx_Oracle.connect(user=ORACLE_USER, password=ORACLE_PASSWORD, dsn=ORACLE_DSN)
        print("Connection successful.")
        
        cursor = connection.cursor()
        
        print(f"\nExecuting query:\n{query}\n")
        cursor.execute(query)
        
        # Get column names from the cursor description
        column_names = [desc[0] for desc in cursor.description]
        
        rows = cursor.fetchall()
        
        if not rows:
            print("--- No results found. ---")
            return

        # Print header
        header = " | ".join(f"{name:<20}" for name in column_names)
        print(header)
        print("-" * len(header))

        # Print data rows
        for row in rows:
            row_str = " | ".join(f"{str(item):<20}" for item in row)
            print(row_str)

    except cx_Oracle.Error as e:
        print(f"Oracle Error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if connection:
            connection.close()
            print("\nConnection closed.")

if __name__ == "__main__":
    # Query provided by the user
    user_query = "select * from project_work_time_h where PJWT_STCODE = '100899' and PJWT_DATE BETWEEN '20251201' AND '20251201'"
    execute_query(user_query)

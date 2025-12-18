import cx_Oracle
import os
import time

def test_connection():
    """Test Oracle database connection"""

    # Get connection details from environment variables
    host = os.getenv('ORACLE_HOST', 'oracle')
    port = os.getenv('ORACLE_PORT', '1521')
    sid = os.getenv('ORACLE_SID', 'XE')
    user = os.getenv('ORACLE_USER', 'system')
    password = os.getenv('ORACLE_PASSWORD', 'oracle')

    # Create DSN
    dsn = cx_Oracle.makedsn(host, port, sid=sid)

    print(f"Connecting to Oracle Database...")
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"SID: {sid}")
    print(f"User: {user}")
    print(f"DSN: {dsn}")

    try:
        # Attempt connection
        connection = cx_Oracle.connect(user=user, password=password, dsn=dsn)

        print("\n✓ Successfully connected to Oracle Database!")

        # Get database version
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM v$version")

        print("\nDatabase Version:")
        for row in cursor:
            print(f"  {row[0]}")

        # Test query
        cursor.execute("SELECT sysdate FROM dual")
        result = cursor.fetchone()
        print(f"\nCurrent Database Time: {result[0]}")

        # Close connection
        cursor.close()
        connection.close()

        print("\n✓ Connection test completed successfully!")
        return True

    except cx_Oracle.DatabaseError as e:
        error, = e.args
        print(f"\n✗ Database connection failed!")
        print(f"Error code: {error.code}")
        print(f"Error message: {error.message}")
        return False
    except Exception as e:
        print(f"\n✗ Unexpected error: {str(e)}")
        return False

if __name__ == "__main__":
    # Wait a bit for Oracle to be ready
    print("Waiting for Oracle database to be ready...")
    time.sleep(10)

    test_connection()

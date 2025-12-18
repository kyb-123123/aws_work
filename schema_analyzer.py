import cx_Oracle
import os

# --- Configuration (from main.py) ---
ORACLE_USER = "pbkadmin"
ORACLE_PASSWORD = "alsudhktjrfb"
ORACLE_DSN = "43.202.23.76:1521/orcl"

def analyze_tables():
    """Connects to the Oracle database and fetches the schema for specified tables."""
    connection = None
    try:
        # Instant Client 경로 설정 (환경에 따라 필요할 수 있음)
        # try:
        #     cx_Oracle.init_oracle_client(lib_dir=r"C:\\instantclient_11_2")
        # except cx_Oracle.Error:
        #     print("Oracle Instant Client not found, continuing without it.")
        #     pass

        print("Connecting to Oracle database...")
        connection = cx_Oracle.connect(user=ORACLE_USER, password=ORACLE_PASSWORD, dsn=ORACLE_DSN)
        print("Connection successful.")
        
        cursor = connection.cursor()

        tables_to_analyze = ['PROJECT_WORK_TIME_H', 'PROJECT_WORK_TIME_D']
        
        for table_name in tables_to_analyze:
            print(f"\n--- Analyzing Table: {table_name} ---")
            
            # 쿼리: 컬럼명, 데이터타입, 길이, NULL 허용 여부, 기본값, 주석 조회
            query = """
                SELECT 
                    C.COLUMN_NAME, 
                    C.DATA_TYPE, 
                    C.DATA_LENGTH, 
                    C.NULLABLE, 
                    C.DATA_DEFAULT,
                    CC.COMMENTS
                FROM USER_TAB_COLUMNS C
                LEFT JOIN USER_COL_COMMENTS CC ON C.TABLE_NAME = CC.TABLE_NAME AND C.COLUMN_NAME = CC.COLUMN_NAME
                WHERE C.TABLE_NAME = :table_name
                ORDER BY C.COLUMN_ID
            """
            
            cursor.execute(query, table_name=table_name)
            
            rows = cursor.fetchall()
            
            if not rows:
                print(f"Table '{table_name}' not found or has no columns.")
                continue

            # 헤더 출력
            print(f"{ 'Column Name':<25} { 'Data Type':<20} { 'Length':<10} { 'Nullable':<10} { 'Default':<20} {'Comments'}")
            print("-" * 120)

            # 데이터 출력
            for row in rows:
                column_name, data_type, data_length, nullable, data_default, comments = row
                
                # 기본값과 주석이 None이면 빈 문자열로 표시
                data_default_str = str(data_default).strip() if data_default is not None else ''
                comments_str = comments if comments is not None else ''

                print(f"{column_name:<25} {data_type:<20} {data_length:<10} {nullable:<10} {data_default_str:<20} {comments_str}")

    except cx_Oracle.Error as e:
        print(f"Oracle Error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if connection:
            connection.close()
            print("\nConnection closed.")

if __name__ == "__main__":
    analyze_tables()

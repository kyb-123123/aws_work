import cx_Oracle
import json

# DB 연결
dsn = cx_Oracle.makedsn("54.180.190.149", 1521, service_name="orcl")
conn = cx_Oracle.connect(user="pbkadmin", password="posbank12#$", dsn=dsn, encoding="UTF-8")
cursor = conn.cursor()

# APPV_DOC 테이블 구조 확인
query = """
SELECT COLUMN_NAME, DATA_TYPE, DATA_LENGTH, NULLABLE
FROM USER_TAB_COLUMNS
WHERE TABLE_NAME = 'APPV_DOC'
ORDER BY COLUMN_ID
"""

cursor.execute(query)
columns = cursor.fetchall()

print("=== APPV_DOC 테이블 구조 ===")
print(f"{'컬럼명':<30} {'데이터타입':<15} {'길이':<10} {'NULL':<5}")
print("="*70)

for col in columns:
    print(f"{col[0]:<30} {col[1]:<15} {str(col[2]):<10} {col[3]:<5}")

cursor.close()
conn.close()

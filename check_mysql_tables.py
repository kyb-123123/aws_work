import mysql.connector

# MySQL 연결
conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='pos123123',
    database='posbankintra'
)

cursor = conn.cursor()

# 테이블 목록 조회
cursor.execute("SHOW TABLES")
tables = cursor.fetchall()

print("=== posbankintra 데이터베이스 테이블 목록 ===")
for table in tables:
    print(table[0])

print("\n\n=== 문서 관련 테이블 찾기 ===")
for table in tables:
    table_name = table[0]
    if 'doc' in table_name.lower() or 'appv' in table_name.lower() or 'document' in table_name.lower():
        print(f"\n[{table_name}] 테이블 구조:")
        cursor.execute(f"DESCRIBE {table_name}")
        columns = cursor.fetchall()
        for col in columns:
            print(f"  {col[0]:<30} {col[1]:<20} {col[2]:<10} {col[3]:<10}")

cursor.close()
conn.close()

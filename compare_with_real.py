import cx_Oracle
import json

# 실서버 연결 정보
ORACLE_USER = "pbkadmin"
ORACLE_PASSWORD = "alsudhktjrfb"
ORACLE_DSN = "54.180.190.149:1521/orcl"

def compare_with_real():
    """실서버 데이터와 비교 분석"""
    try:
        connection = cx_Oracle.connect(
            user=ORACLE_USER,
            password=ORACLE_PASSWORD,
            dsn=ORACLE_DSN
        )
        cursor = connection.cursor()

        print("=" * 80)
        print("실서버 데이터 패턴 분석")
        print("=" * 80)

        # 1. 시간대(PJWT_TIME) 분포 확인
        print("\n[1] PJWT_TIME 사용 패턴 (최근 100건):")
        print("-" * 80)
        cursor.execute("""
            SELECT PJWT_TIME, COUNT(*) as CNT
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_DATE >= TO_CHAR(SYSDATE - 3, 'YYYYMMDD')
            GROUP BY PJWT_TIME
            ORDER BY PJWT_TIME
        """)
        times = cursor.fetchall()
        print(f"{'시간':<10} {'건수':<10}")
        for row in times:
            print(f"{row[0]:<10} {row[1]:<10}")

        # 2. 근무시간 패턴 확인
        print("\n[2] 일반적인 근무 시간 패턴 (샘플 5명):")
        print("-" * 80)
        cursor.execute("""
            SELECT PJWT_STCODE, PJWT_DATE,
                   LISTAGG(PJWT_TIME, ',') WITHIN GROUP (ORDER BY PJWT_TIME) as TIMES
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_DATE = (SELECT MAX(PJWT_DATE) FROM PROJECT_WORK_TIME_D)
            GROUP BY PJWT_STCODE, PJWT_DATE
            HAVING COUNT(*) >= 5
            AND ROWNUM <= 5
        """)
        patterns = cursor.fetchall()
        for row in patterns:
            print(f"  사원 {row[0]}, 날짜 {row[1]}")
            print(f"    시간: {row[2]}")

        # 3. PJWT_CONTENT 샘플 확인
        print("\n[3] PJWT_CONTENT 샘플 (최근 5건):")
        print("-" * 80)
        cursor.execute("""
            SELECT PJWT_TIME, PJWT_CONTENT, LENGTH(PJWT_CONTENT) as LEN
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_DATE >= TO_CHAR(SYSDATE - 1, 'YYYYMMDD')
            AND ROWNUM <= 5
            ORDER BY PJWT_DATE DESC, PJWT_TIME
        """)
        contents = cursor.fetchall()
        for row in contents:
            content_preview = row[1][:80] if row[1] else ''
            print(f"  시간: {row[0]}, 길이: {row[2]}")
            print(f"    내용: {content_preview}...")

        # 4. 시작시간과 종료시간 확인
        print("\n[4] 시작/종료 시간 통계:")
        print("-" * 80)
        cursor.execute("""
            SELECT
                MIN(PJWT_TIME) as 시작시간,
                MAX(PJWT_TIME) as 종료시간,
                COUNT(DISTINCT PJWT_TIME) as 시간대수
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_DATE >= TO_CHAR(SYSDATE - 7, 'YYYYMMDD')
            GROUP BY PJWT_DATE, PJWT_STCODE
            HAVING COUNT(*) >= 5
            AND ROWNUM <= 10
        """)
        stats = cursor.fetchall()
        for row in stats:
            print(f"  시작: {row[0]}, 종료: {row[1]}, 총 {row[2]}시간대")

        # 5. 점심시간(12시) 포함 여부
        print("\n[5] 점심시간(12시) 사용 여부:")
        print("-" * 80)
        cursor.execute("""
            SELECT
                COUNT(CASE WHEN PJWT_TIME = '12' THEN 1 END) as 사용,
                COUNT(CASE WHEN PJWT_TIME != '12' THEN 1 END) as 미사용
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_DATE >= TO_CHAR(SYSDATE - 7, 'YYYYMMDD')
        """)
        lunch = cursor.fetchone()
        print(f"  12시 사용: {lunch[0]}건")
        print(f"  12시 미사용: {lunch[1]}건")

        # 6. 현재 프롬프트 설정 확인
        print("\n[6] 현재 프롬프트 설정:")
        print("-" * 80)
        print("  time_slots = ['09', '10', '11', '13', '14', '15', '16', '17']")
        print("  총 8시간 (점심시간 12시 제외)")

        cursor.close()
        connection.close()

        print("\n" + "=" * 80)
        print("분석 완료!")
        print("=" * 80)

    except cx_Oracle.Error as e:
        print(f"\n❌ Oracle 연결 오류: {e}")
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")

if __name__ == "__main__":
    compare_with_real()

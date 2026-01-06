import cx_Oracle

# 실서버 연결 정보
ORACLE_USER = "pbkadmin"
ORACLE_PASSWORD = "alsudhktjrfb"
ORACLE_DSN = "54.180.190.149:1521/orcl"

def check_real_format():
    """실서버 데이터 포맷 상세 확인"""
    try:
        connection = cx_Oracle.connect(
            user=ORACLE_USER,
            password=ORACLE_PASSWORD,
            dsn=ORACLE_DSN
        )
        cursor = connection.cursor()

        print("=" * 80)
        print("실서버 데이터 포맷 상세 분석")
        print("=" * 80)

        # 사원 100899의 20251201 데이터 확인
        print("\n[1] 사원 100899, 날짜 20251201 - D 테이블 데이터:")
        print("-" * 80)
        cursor.execute("""
            SELECT
                PJWT_DATE, PJW_CODE, PJWT_STCODE, PJWT_TIME,
                PJWT_CONTENT, PJWT_TYPE, FILECODE,
                REG_STCODE, REG_DATE, REG_ISTCODE, REG_IDATE,
                IS_30MIN, ACTUAL_TIME, INPUT_PROGRAM
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_STCODE = '100899' AND PJWT_DATE = '20251201'
            ORDER BY PJWT_TIME
        """)

        rows = cursor.fetchall()
        if rows:
            print(f"총 {len(rows)}건 발견")
            for i, row in enumerate(rows[:3]):  # 처음 3건만 출력
                print(f"\n--- 레코드 {i+1} ---")
                print(f"  PJWT_DATE: '{row[0]}' (타입: {type(row[0]).__name__})")
                print(f"  PJW_CODE: '{row[1]}' (타입: {type(row[1]).__name__})")
                print(f"  PJWT_STCODE: '{row[2]}' (타입: {type(row[2]).__name__})")
                print(f"  PJWT_TIME: '{row[3]}' (타입: {type(row[3]).__name__})")
                print(f"  PJWT_CONTENT: '{row[4][:50] if row[4] else None}...'")
                print(f"  PJWT_TYPE: '{row[5]}' (타입: {type(row[5]).__name__})")
                print(f"  FILECODE: {row[6]}")
                print(f"  REG_STCODE: '{row[7]}'")
                print(f"  REG_DATE: {row[8]}")
                print(f"  REG_ISTCODE: '{row[9]}'")
                print(f"  REG_IDATE: {row[10]}")
                print(f"  IS_30MIN: '{row[11]}' (타입: {type(row[11]).__name__ if row[11] else 'None'})")
                print(f"  ACTUAL_TIME: {row[12]} (타입: {type(row[12]).__name__ if row[12] else 'None'})")
                print(f"  INPUT_PROGRAM: {row[13]}")
        else:
            print("데이터 없음")

        # H 테이블도 확인
        print("\n[2] 사원 100899, 날짜 20251201 - H 테이블 데이터:")
        print("-" * 80)
        cursor.execute("""
            SELECT
                PJWT_DATE, PJW_CODE, PJWT_STCODE,
                PJWT_PLAN_MEMO, PJWT_ETC_MEMO, FILECODE, T_TIME,
                REG_STCODE, REG_DATE, REG_ISTCODE, REG_IDATE,
                CONFIRM_YN, CONFIRM_STCODE, CONFIRM_DATE
            FROM PROJECT_WORK_TIME_H
            WHERE PJWT_STCODE = '100899' AND PJWT_DATE = '20251201'
            ORDER BY PJW_CODE
        """)

        h_rows = cursor.fetchall()
        if h_rows:
            print(f"총 {len(h_rows)}건 발견")
            for i, row in enumerate(h_rows):
                print(f"\n--- 레코드 {i+1} ---")
                print(f"  PJWT_DATE: '{row[0]}'")
                print(f"  PJW_CODE: '{row[1]}'")
                print(f"  PJWT_STCODE: '{row[2]}'")
                print(f"  T_TIME: {row[6]}")
                print(f"  REG_STCODE: '{row[7]}'")
                print(f"  REG_ISTCODE: '{row[9]}'")
        else:
            print("데이터 없음")

        # 다양한 PJWT_TIME 포맷 확인
        print("\n[3] PJWT_TIME 포맷 분석 (전체 데이터 샘플):")
        print("-" * 80)
        cursor.execute("""
            SELECT DISTINCT PJWT_TIME, LENGTH(PJWT_TIME) as LEN
            FROM PROJECT_WORK_TIME_D
            WHERE ROWNUM <= 50
            ORDER BY PJWT_TIME
        """)
        time_formats = cursor.fetchall()
        for row in time_formats:
            print(f"  '{row[0]}' (길이: {row[1]})")

        # IS_30MIN과 ACTUAL_TIME 패턴 확인
        print("\n[4] IS_30MIN과 ACTUAL_TIME 패턴:")
        print("-" * 80)
        cursor.execute("""
            SELECT
                IS_30MIN,
                ACTUAL_TIME,
                COUNT(*) as CNT
            FROM PROJECT_WORK_TIME_D
            WHERE ROWNUM <= 100
            GROUP BY IS_30MIN, ACTUAL_TIME
            ORDER BY CNT DESC
        """)
        patterns = cursor.fetchall()
        for row in patterns:
            print(f"  IS_30MIN='{row[0]}', ACTUAL_TIME={row[1]} → {row[2]}건")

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
    check_real_format()

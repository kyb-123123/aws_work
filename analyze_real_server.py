import cx_Oracle
import json

# 실서버 연결 정보
ORACLE_USER = "pbkadmin"
ORACLE_PASSWORD = "alsudhktjrfb"
ORACLE_DSN = "54.180.190.149:1521/orcl"

def analyze_real_server():
    """실서버 데이터 구조 분석"""
    try:
        connection = cx_Oracle.connect(
            user=ORACLE_USER,
            password=ORACLE_PASSWORD,
            dsn=ORACLE_DSN
        )
        cursor = connection.cursor()

        print("=" * 80)
        print("실서버 연결 성공!")
        print("=" * 80)

        # 1. PROJECT_WORK_TIME_D 테이블 구조 확인
        print("\n[1] PROJECT_WORK_TIME_D 테이블 컬럼 구조:")
        print("-" * 80)
        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE, NULLABLE
            FROM USER_TAB_COLUMNS
            WHERE TABLE_NAME = 'PROJECT_WORK_TIME_D'
            ORDER BY COLUMN_ID
        """)
        d_columns = cursor.fetchall()
        for col in d_columns:
            print(f"  {col[0]:<20} {col[1]:<15} NULL허용: {col[2]}")

        # 2. PROJECT_WORK_TIME_H 테이블 구조 확인
        print("\n[2] PROJECT_WORK_TIME_H 테이블 컬럼 구조:")
        print("-" * 80)
        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE, NULLABLE
            FROM USER_TAB_COLUMNS
            WHERE TABLE_NAME = 'PROJECT_WORK_TIME_H'
            ORDER BY COLUMN_ID
        """)
        h_columns = cursor.fetchall()
        for col in h_columns:
            print(f"  {col[0]:<20} {col[1]:<15} NULL허용: {col[2]}")

        # 3. 샘플 데이터 조회 (최근 1명의 1일치 데이터)
        print("\n[3] PROJECT_WORK_TIME_D 샘플 데이터 (최근 1건):")
        print("-" * 80)
        cursor.execute("""
            SELECT * FROM PROJECT_WORK_TIME_D
            WHERE ROWNUM = 1
            ORDER BY PJWT_DATE DESC
        """)
        d_sample = cursor.fetchone()
        if d_sample:
            d_col_names = [desc[0] for desc in cursor.description]
            sample_dict = {}
            for i, col_name in enumerate(d_col_names):
                value = d_sample[i]
                if value is not None:
                    sample_dict[col_name] = str(value)
                else:
                    sample_dict[col_name] = None
            print(json.dumps(sample_dict, indent=2, ensure_ascii=False))

        # 4. PROJECT_WORK_TIME_H 샘플 데이터
        print("\n[4] PROJECT_WORK_TIME_H 샘플 데이터 (최근 1건):")
        print("-" * 80)
        cursor.execute("""
            SELECT * FROM PROJECT_WORK_TIME_H
            WHERE ROWNUM = 1
            ORDER BY PJWT_DATE DESC
        """)
        h_sample = cursor.fetchone()
        if h_sample:
            h_col_names = [desc[0] for desc in cursor.description]
            h_sample_dict = {}
            for i, col_name in enumerate(h_col_names):
                value = h_sample[i]
                if value is not None:
                    h_sample_dict[col_name] = str(value)
                else:
                    h_sample_dict[col_name] = None
            print(json.dumps(h_sample_dict, indent=2, ensure_ascii=False))

        # 5. 일별/사원별 통계
        print("\n[5] 최근 데이터 통계:")
        print("-" * 80)
        cursor.execute("""
            SELECT
                PJWT_DATE,
                COUNT(DISTINCT PJWT_STCODE) as 사원수,
                COUNT(*) as 총레코드수
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_DATE >= TO_CHAR(SYSDATE - 7, 'YYYYMMDD')
            GROUP BY PJWT_DATE
            ORDER BY PJWT_DATE DESC
        """)
        stats = cursor.fetchall()
        for row in stats:
            print(f"  날짜: {row[0]}, 사원수: {row[1]}명, 레코드: {row[2]}건")

        # 6. 필수 필드 NULL 체크
        print("\n[6] D 테이블 필수 필드 NULL 여부 체크:")
        print("-" * 80)
        cursor.execute("""
            SELECT
                COUNT(*) as 전체,
                COUNT(REG_ISTCODE) as REG_ISTCODE_있음,
                COUNT(ACTUAL_TIME) as ACTUAL_TIME_있음,
                COUNT(IS_30MIN) as IS_30MIN_있음
            FROM PROJECT_WORK_TIME_D
            WHERE ROWNUM <= 100
        """)
        null_check = cursor.fetchone()
        print(f"  전체: {null_check[0]}건")
        print(f"  REG_ISTCODE NULL아닌것: {null_check[1]}건")
        print(f"  ACTUAL_TIME NULL아닌것: {null_check[2]}건")
        print(f"  IS_30MIN NULL아닌것: {null_check[3]}건")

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
    analyze_real_server()

# Oracle 테이블 구조 및 데이터 분석 결과 (v2)

## 1. 테이블 구조 (재분석)

### PROJECT_WORK_TIME_H (헤더 테이블)
| 컬럼명 | 데이터 타입 | 설명 | 샘플값 |
|---|---|---|---|
| PJWT_DATE | VARCHAR2(8) | 작업 날짜 (YYYYMMDD) | '20250909' |
| PJW_CODE | VARCHAR2(6) | 프로젝트 업무 코드 | '003243' |
| PJWT_STCODE | VARCHAR2(6) | 사원 코드 | '100899' |
| PJWT_PLAN_MEMO | VARCHAR2 | 내일 업무 계획 | NULL |
| PJWT_ETC_MEMO | VARCHAR2 | 참고사항 및 건의사항 | NULL |
| FILECODE | VARCHAR2 | 첨부파일 코드 | NULL |
| T_TIME | NUMBER | 총 작업 시간 (시간 단위) | 8.0 |
| REG_STCODE | VARCHAR2 | 등록자 사번 | '100899' |
| REG_DATE | DATE | 등록일시 | '2025-09-09 ...' |
| REG_ISTCODE | VARCHAR2 | 최초 등록자 사번 | '100899' |
| REG_IDATE | DATE | 최초 등록일시 | '2025-09-09 ...' |
| CONFIRM_YN | VARCHAR2(1) | 확인 여부 (Y/N) | 'N' |
| CONFIRM_STCODE | VARCHAR2 | 확인자 사번 | NULL |
| CONFIRM_DATE | DATE | 확인일시 | NULL |

**Primary Key**: PJWT_DATE + PJW_CODE + PJWT_STCODE

---

### PROJECT_WORK_TIME_D (상세 테이블)
| 컬럼명 | 데이터 타입 | 설명 | 샘플값 |
|---|---|---|---|
| PJWT_DATE | VARCHAR2(8) | 작업 날짜 (YYYYMMDD) | '20251202' |
| PJW_CODE | VARCHAR2(6) | 프로젝트 업무 코드 | '003243' |
| PJWT_STCODE | VARCHAR2(6) | 사원 코드 | '100899' |
| PJWT_TIME | NUMBER(2) | 시간대 (8~19) | 8, 9, 10... |
| PJWT_CONTENT | VARCHAR2 | 업무 세부 내용 | '더존 아마란스 연동 & 쇼핑몰 관리자 기능 추가' |
| PJWT_TYPE | VARCHAR2(4) | 작업 유형 (BAS 코드) | 'J404' |
| FILECODE | VARCHAR2 | 첨부파일 코드 | NULL |
| IS_30MIN | VARCHAR2(1) | 30분 여부 (Y/N) | 'Y' or NULL |
| ACTUAL_TIME | NUMBER | 실제 작업 시간 (시간 단위) | 0.5 or 1.0 |

**Primary Key**: PJWT_DATE + PJW_CODE + PJWT_STCODE + PJWT_TIME

---

## 2. 고정값 정리 (재분석)

### 사용자 입력 기반 고정값
```sql
PJWT_STCODE = '100899'  -- 강영보 사원 코드 (로그인 사용자에 따라 변경)
PJWT_TYPE   = 'J404'    -- 작업 유형 코드 (UI에서 선택 또는 기본값)
```

### 시스템 처리 고정값 (신규 등록 시)
```sql
REG_STCODE     = '100899'  -- PJWT_STCODE와 동일
REG_ISTCODE    = '100899'  -- PJWT_STCODE와 동일
CONFIRM_YN     = 'N'       -- 항상 'N'으로 시작
PJWT_PLAN_MEMO = NULL      -- 기본값 NULL
PJWT_ETC_MEMO  = NULL      -- 기본값 NULL
FILECODE       = NULL      -- 기본값 NULL
CONFIRM_STCODE = NULL      -- 기본값 NULL
CONFIRM_DATE   = NULL      -- 기본값 NULL
```

### DB 처리 값
```sql
REG_DATE  = SYSDATE  -- DB서버의 현재 시간으로 자동 입력
REG_IDATE = SYSDATE  -- DB서버의 현재 시간으로 자동 입력
```

### 변수 값 (매번 변경)
```sql
PJWT_DATE    = '...'       -- 등록할 날짜 (YYYYMMDD)
PJW_CODE     = '...'       -- 프로젝트 업무 코드
T_TIME       = 8           -- 총 작업 시간
PJWT_CONTENT = '...'       -- 시간대별 작업 내용
```

---

## 3. MERGE 쿼리 검증 (재분석)

### ✅ 헤더 테이블 MERGE (v2 - 완전한 형태)
```sql
MERGE INTO PROJECT_WORK_TIME_H H
USING (
    SELECT
        '20251202' AS PJWT_DATE,
        '003243' AS PJW_CODE,
        '100899' AS PJWT_STCODE,
        8 AS T_TIME
    FROM DUAL
) S
ON (
    H.PJWT_DATE = S.PJWT_DATE
    AND H.PJW_CODE = S.PJW_CODE
    AND H.PJWT_STCODE = S.PJWT_STCODE
)
WHEN MATCHED THEN
    UPDATE 
        SET H.T_TIME = S.T_TIME,
            H.REG_STCODE = S.PJWT_STCODE, -- 수정자 정보 업데이트
            H.REG_DATE = SYSDATE          -- 수정일시 업데이트
WHEN NOT MATCHED THEN
    INSERT (
        PJWT_DATE, PJW_CODE, PJWT_STCODE, T_TIME,
        PJWT_PLAN_MEMO, PJWT_ETC_MEMO, FILECODE, 
        REG_STCODE, REG_DATE, REG_ISTCODE, REG_IDATE,
        CONFIRM_YN, CONFIRM_STCODE, CONFIRM_DATE
    )
    VALUES (
        S.PJWT_DATE, S.PJW_CODE, S.PJWT_STCODE, S.T_TIME,
        NULL, NULL, NULL,
        S.PJWT_STCODE, SYSDATE, S.PJWT_STCODE, SYSDATE, -- 등록자/일시, 최초 등록자/일시
        'N', NULL, NULL                                -- 확인 관련 필드
    );
```
**참고**: `REG_DATE`와 `REG_IDATE`는 DB의 `SYSDATE`를 사용하여 서버 시간을 기준으로 자동 입력되도록 하는 것이 가장 이상적입니다.

### ✅ 상세 테이블 MERGE (기존과 동일)
```sql
MERGE INTO PROJECT_WORK_TIME_D D
USING (
    SELECT '20251202' AS PJWT_DATE, '003243' AS PJW_CODE, '100899' AS PJWT_STCODE,
           8 AS PJWT_TIME, '샘플 업무 내용' AS PJWT_CONTENT, 'J404' AS PJWT_TYPE, 
           0.5 AS ACTUAL_TIME, 'Y' AS IS_30MIN, NULL AS FILECODE FROM DUAL
    -- ... (이하 생략)
) S
ON (
    D.PJWT_DATE = S.PJWT_DATE
    AND D.PJW_CODE = S.PJW_CODE
    AND D.PJWT_STCODE = S.PJWT_STCODE
    AND D.PJWT_TIME = S.PJWT_TIME
)
WHEN MATCHED THEN
    UPDATE SET
        D.PJWT_CONTENT = S.PJWT_CONTENT,
        D.ACTUAL_TIME = S.ACTUAL_TIME,
        D.IS_30MIN = S.IS_30MIN
WHEN NOT MATCHED THEN
    INSERT (
        PJWT_DATE, PJW_CODE, PJWT_STCODE, PJWT_TIME,
        PJWT_CONTENT, PJWT_TYPE, ACTUAL_TIME, IS_30MIN, FILECODE
    )
    VALUES (
        S.PJWT_DATE, S.PJW_CODE, S.PJWT_STCODE, S.PJWT_TIME,
        S.PJWT_CONTENT, S.PJWT_TYPE, S.ACTUAL_TIME, S.IS_30MIN, S.FILECODE
    );
```

---
## 4. 결론 (v2)

- **`PROJECT_WORK_TIME_H` 테이블에는 기존에 파악된 것 외에 등록/수정/확인 관련 히스토리성 컬럼들이 다수 존재한다.**
- 신규 데이터를 `INSERT` 할 때, 이 히스토리성 컬럼들에 대해서도 **고정값(`'N'`, `NULL`) 및 시스템 값(`SYSDATE`, `PJWT_STCODE`)을 반드시 함께** 넣어주어야 기존 시스템과 동일한 데이터 정합성을 유지할 수 있다.
- 업데이트된 `MERGE 쿼리 (v2)`는 이를 모두 반영한 완전한 형태의 쿼리이다.
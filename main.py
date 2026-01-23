import os
import sys

try:
    import cx_Oracle  # Docker 환경에서는 cx_Oracle 사용
    print("Using cx_Oracle", file=sys.stderr)
except ImportError:
    import oracledb
    print("Using oracledb - initializing thick mode...", file=sys.stderr)
    # Thick mode로 초기화 (Oracle 11g 지원)
    try:
        oracledb.init_oracle_client(lib_dir=r"C:\instanceClient_11_2")
        print("Oracle Client thick mode initialized successfully!", file=sys.stderr)
    except Exception as e:
        print(f"Warning: Could not initialize thick mode: {e}", file=sys.stderr)
    cx_Oracle = oracledb  # Windows 환경에서는 oracledb 사용
import pymysql as mysql_connector
from pymysql.cursors import DictCursor
import anthropic
import json
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv
from datetime import datetime, timedelta
from urllib.parse import quote
import xlwt
import io

import time

# .env 파일 로드
load_dotenv()

# --- Configuration ---
# Load active environment and then load the correct prefixed variables
DB_ENVIRONMENT = os.getenv("DB_ENVIRONMENT", "DEV") # Default to DEV

if DB_ENVIRONMENT == "PROD":
    ORACLE_USER = os.getenv("PROD_ORACLE_USER")
    ORACLE_PASSWORD = os.getenv("PROD_ORACLE_PASSWORD")
    ORACLE_DSN = os.getenv("PROD_ORACLE_DSN")
else: # DEV
    ORACLE_USER = os.getenv("DEV_ORACLE_USER")
    ORACLE_PASSWORD = os.getenv("DEV_ORACLE_PASSWORD")
    ORACLE_DSN = os.getenv("DEV_ORACLE_DSN")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
TINYMCE_API_KEY = os.getenv("TINYMCE_API_KEY", "no-api-key")

# MySQL settings are not prefixed as they are not in use
MYSQL_USER = os.getenv("MYSQL_USER")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
MYSQL_HOST = os.getenv("MYSQL_HOST")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE")

# --- Pydantic Models ---
class AIWorkLogRequest(BaseModel):
    pjwtDate: str
    pjwtStcode: str
    contents: List[str]

class WorkLogDetail(BaseModel):
    time: str
    pjwCode: str
    content: str
    type: str
    is_30min: Optional[bool] = None

# --- FastAPI App Initialization ---
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="static")

# --- Database Connection Pool ---
oracle_pool = None
max_retries = 2  # 빠른 시작을 위해 재시도 횟수 감소
retry_delay = 2  # seconds

for attempt in range(max_retries):
    try:
        print(f"Attempting to connect to Oracle DB (Attempt {attempt + 1}/{max_retries})...")
        oracle_pool = cx_Oracle.SessionPool(user=ORACLE_USER, password=ORACLE_PASSWORD, dsn=ORACLE_DSN, min=1, max=5, increment=1)
        print("[OK] Oracle connection pool created successfully.")
        break # Exit loop on success
    except cx_Oracle.Error as e:
        print(f"[WARNING] Oracle connection failed: {e}")
        if attempt < max_retries - 1:
            print(f"Retrying in {retry_delay} seconds...")
            time.sleep(retry_delay)
        else:
            print("[ERROR] Could not connect to Oracle DB after all retries. The application will run without DB functionality.")
            oracle_pool = None

# --- Helper Functions ---
def merge_similar_tasks(contents: list) -> list:
    """비슷한 업무를 하나로 통합하는 함수"""
    if not contents:
        return []

    # 키워드 기반 그룹화
    groups = {}
    used = set()

    for content in contents:
        if content in used:
            continue

        # 핵심 키워드 추출 (첫 번째 주요 단어)
        # "쇼핑몰 소프트웨어 기능 추가" -> "쇼핑몰"
        # "Oracle 10g Convert 작업" -> "Oracle"
        words = content.split()
        if not words:
            continue

        # 첫 단어를 키워드로 사용
        keyword = words[0]

        # 특수 케이스 처리
        if keyword in ['php82', 'PHP', 'php']:
            keyword = 'PHP'
        elif keyword in ['Oracle', 'oracle', 'ORACLE']:
            keyword = 'Oracle'
        elif keyword in ['MDM', 'RDS', 'AWS']:
            keyword = keyword
        elif keyword == '더존':
            keyword = '더존'
        elif keyword in ['podman', 'Podman']:
            keyword = 'Podman'

        if keyword not in groups:
            groups[keyword] = []
        groups[keyword].append(content)
        used.add(content)

    # 각 그룹에서 대표 업무명 생성
    result = []
    for keyword, items in groups.items():
        if len(items) == 1:
            # 항목이 1개면 간소화
            simplified = simplify_task_name(items[0])
            result.append(simplified)
        else:
            # 여러 항목이면 통합 이름 생성
            simplified = simplify_task_name(items[0])
            result.append(simplified)

    return result

def simplify_task_name(content: str) -> str:
    """업무명을 간소화하는 함수"""
    # 제거할 접미사 패턴들
    remove_patterns = [
        ' 요구사항 분석 및 설계 검토',
        ' 기능 추가 개발 작업',
        ' 기능 구현 및 테스트',
        ' 기능 통합 테스트 및 버그 수정',
        ' 환경 설정 및 준비',
        ' - 데이터베이스 스키마 분석',
        ' - 테이블 구조 변환',
        ' - 데이터 마이그레이션 수행',
        ' - 인덱스 및 제약조건 변환',
        ' - 프로시저 및 함수 변환',
        ' - 변환 결과 검증 및 테스트',
        ' - 성능 최적화 및 튜닝',
        ' 완료 및 문서 정리',
        ' 검토', ' 구매 진행', ' 분석', ' 처리', ' 테스트',
        ' 결과 확인 및 문서화', ' 결과 정리',
        ' 환경 분석 및 요구사항 검토',
        ' 컨테이너 이미지 준비 및 다운로드',
        ' 설정 파일 작성 및 구성',
        ' 컨테이너 실행 및 초기 설정',
        ' 확장 모듈 설치 및 구성',
        ' 볼륨 마운트 및 네트워크 설정',
        ' 컨테이너 테스트 및 검증',
        ' 자동 시작 서비스 설정',
        ' 설정 문서화 및 정리',
        ' 준비 및 요구사항 분석',
        ' 컨테이너 이미지 구성 및 설정',
        ' 네트워크 및 볼륨 설정',
        ' 실행 테스트 및 디버깅',
        ' 환경 확인 및 배포 준비',
        ' 패키지 빌드 및 검증',
        ' 운영 환경 배포 실행',
        ' 후 동작 확인 및 검증',
        ' 완료 보고서 작성 및 정리',
    ]

    result = content
    for pattern in remove_patterns:
        if pattern in result:
            result = result.replace(pattern, '')

    # 앞뒤 공백 제거
    result = result.strip()

    # 너무 짧아지면 원본 사용
    if len(result) < 3:
        return content

    return result

def get_claude_system_prompt() -> str:
    time_slots = ["08", "09", "10", "11", "13", "14", "15", "16", "17"] # 08시 시작, 12시 제외, 9시간

    prompt = f"""
        You are an intelligent assistant that helps create a daily work log.

        **CRITICAL RULES:**
        1.  You MUST use ALL of these time slots: {time_slots}
        2.  NEVER skip time slots 13, 14, 15, 16 - these are required working hours
        3.  The workday is from 08:30 to 17:30, with lunch break from 12:00 to 13:00 (slot "12" is excluded)

        **Time Slot Rules:**
        - Slot "08": is_30min = true, ACTUAL_TIME = 0.5 (08:30-09:00)
        - Slots "09", "10", "11": is_30min = false, ACTUAL_TIME = 1.0
        - Slots "13", "14", "15", "16": is_30min = false, ACTUAL_TIME = 1.0
        - Slot "17": is_30min = true, ACTUAL_TIME = 0.5 (17:00-17:30)

        **Task Distribution - VERY IMPORTANT:**
        - Keep task names SHORT and SIMPLE (e.g., "쇼핑몰 기능 개발", "서버 유지보수")
        - DO NOT split one task into phases like "준비", "분석", "설계", "개발", "테스트", "검토"
        - If user mentions one task, REPEAT the SAME content across multiple time slots
        - ❌ WRONG: "쇼핑몰 기능 분석" / "쇼핑몰 기능 설계" / "쇼핑몰 기능 개발" / "쇼핑몰 기능 테스트"
        - ✅ CORRECT: "쇼핑몰 기능 개발" / "쇼핑몰 기능 개발" / "쇼핑몰 기능 개발" / "쇼핑몰 기능 개발"
        - For each slot: pjwCode = "003243", type = "J404"

        **Output Format:**
        - Output ONLY a valid JSON array
        - NO markdown formatting (no ```json)
        - NO explanations before or after the JSON

        **Example:**
        User input: "쇼핑몰 개발"
        Output: Same "쇼핑몰 개발" repeated for all time slots

        **Required JSON Output Format:**
        [
            {{
                "time": "HH",
                "pjwCode": "003243",
                "content": "업무 내용 (간단하게)",
                "type": "J404",
                "is_30min": boolean (optional)
            }}
        ]
    """
    return prompt

def generate_oracle_queries(worklog_request: AIWorkLogRequest, work_details: List[WorkLogDetail], pjwt_date_formatted: str) -> List[str]:
    queries = []

    # 1단계: MERGE headers (외래키 제약조건 때문에 먼저 처리)
    unique_project_codes = {detail.pjwCode for detail in work_details}
    # T_TIME 계산: 각 프로젝트별 시간 수 계산
    project_time_counts = {}
    for detail in work_details:
        time_to_add = 0.5 if detail.is_30min else 1.0
        project_time_counts[detail.pjwCode] = project_time_counts.get(detail.pjwCode, 0) + time_to_add

    for pjw_code in unique_project_codes:
        t_time = project_time_counts.get(pjw_code, 0)
        merge_header_sql = f"""
            MERGE INTO PROJECT_WORK_TIME_H h
            USING (SELECT '{pjwt_date_formatted}' AS PJWT_DATE, '{worklog_request.pjwtStcode}' AS PJWT_STCODE, '{pjw_code}' AS PJW_CODE, {t_time} AS T_TIME FROM DUAL) s
            ON (h.PJWT_DATE = s.PJWT_DATE AND h.PJWT_STCODE = s.PJWT_STCODE AND h.PJW_CODE = s.PJW_CODE)
            WHEN MATCHED THEN
                UPDATE SET h.T_TIME = s.T_TIME, h.REG_STCODE = s.PJWT_STCODE, h.REG_DATE = SYSDATE
            WHEN NOT MATCHED THEN
                INSERT (PJWT_DATE, PJW_CODE, PJWT_STCODE, T_TIME, PJWT_PLAN_MEMO, PJWT_ETC_MEMO, FILECODE, REG_STCODE, REG_DATE, REG_ISTCODE, REG_IDATE, CONFIRM_YN, CONFIRM_STCODE, CONFIRM_DATE)
                VALUES ('{pjwt_date_formatted}', '{pjw_code}', '{worklog_request.pjwtStcode}', {t_time}, NULL, NULL, NULL, '{worklog_request.pjwtStcode}', SYSDATE, '{worklog_request.pjwtStcode}', SYSDATE, 'N', NULL, NULL)
        """
        queries.append(merge_header_sql.strip())

    # 2단계: MERGE details (헤더가 있어야 INSERT 가능)
    for detail in work_details:
        actual_time = 0.5 if detail.is_30min else 1.0
        is_30min_flag = "'Y'" if detail.is_30min else "NULL"
        merge_detail_sql = f"""
            MERGE INTO PROJECT_WORK_TIME_D d
            USING (SELECT '{pjwt_date_formatted}' AS PJWT_DATE, '{worklog_request.pjwtStcode}' AS PJWT_STCODE, '{detail.pjwCode}' AS PJW_CODE, '{detail.time}' AS PJWT_TIME FROM DUAL) s
            ON (d.PJWT_DATE = s.PJWT_DATE AND d.PJWT_STCODE = s.PJWT_STCODE AND d.PJW_CODE = s.PJW_CODE AND d.PJWT_TIME = s.PJWT_TIME)
            WHEN MATCHED THEN
                UPDATE SET PJWT_CONTENT = '{detail.content.replace("'", "''")}', PJWT_TYPE = '{detail.type}', REG_ISTCODE = '{worklog_request.pjwtStcode}', ACTUAL_TIME = {actual_time}, IS_30MIN = {is_30min_flag}, REG_STCODE = '{worklog_request.pjwtStcode}', REG_DATE = SYSDATE
            WHEN NOT MATCHED THEN
                INSERT (PJWT_DATE, PJWT_STCODE, PJW_CODE, PJWT_TIME, PJWT_CONTENT, PJWT_TYPE, REG_ISTCODE, ACTUAL_TIME, IS_30MIN, FILECODE, REG_STCODE, REG_DATE, REG_IDATE, INPUT_PROGRAM)
                VALUES ('{pjwt_date_formatted}', '{worklog_request.pjwtStcode}', '{detail.pjwCode}', '{detail.time}', '{detail.content.replace("'", "''")}', '{detail.type}', '{worklog_request.pjwtStcode}', {actual_time}, {is_30min_flag}, NULL, '{worklog_request.pjwtStcode}', SYSDATE, SYSDATE, NULL)
        """
        queries.append(merge_detail_sql.strip())

    # 3단계: Deletion logic - details (먼저 삭제, 외래키 때문에)
    if work_details:
        valid_keys = {f"{d.pjwCode}{d.time}" for d in work_details}
        if valid_keys:
            formatted_valid_keys = ", ".join([f"'{key}'" for key in valid_keys])
            delete_details_sql = f"""
                DELETE FROM PROJECT_WORK_TIME_D
                WHERE PJWT_DATE = '{pjwt_date_formatted}'
                  AND PJWT_STCODE = '{worklog_request.pjwtStcode}'
                  AND PJW_CODE || PJWT_TIME NOT IN ({formatted_valid_keys})
            """
            queries.append(delete_details_sql.strip())
    else:
        delete_all_details_sql = f"""
            DELETE FROM PROJECT_WORK_TIME_D
            WHERE PJWT_DATE = '{pjwt_date_formatted}' AND PJWT_STCODE = '{worklog_request.pjwtStcode}'
        """
        queries.append(delete_all_details_sql.strip())

    # 4단계: Deletion logic - headers (나중에 삭제)
    if unique_project_codes:
        formatted_unique_project_codes = ", ".join([f"'{code}'" for code in unique_project_codes])
        delete_headers_sql = f"""
            DELETE FROM PROJECT_WORK_TIME_H
            WHERE PJWT_DATE = '{pjwt_date_formatted}'
              AND PJWT_STCODE = '{worklog_request.pjwtStcode}'
              AND PJW_CODE NOT IN ({formatted_unique_project_codes})
        """
        queries.append(delete_headers_sql.strip())
    else:
        delete_all_headers_sql = f"""
            DELETE FROM PROJECT_WORK_TIME_H
            WHERE PJWT_DATE = '{pjwt_date_formatted}' AND PJWT_STCODE = '{worklog_request.pjwtStcode}'
        """
        queries.append(delete_all_headers_sql.strip())

    return queries

# --- API Endpoints ---
@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
async def read_dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/worklog", response_class=HTMLResponse)
async def read_worklog(request: Request):
    return templates.TemplateResponse("worklog.html", {"request": request})

@app.get("/weekly-report", response_class=HTMLResponse)
async def read_weekly_report(request: Request):
    return templates.TemplateResponse("weekly-report.html", {"request": request})

@app.get("/settings", response_class=HTMLResponse)
async def read_settings(request: Request):
    return templates.TemplateResponse("settings.html", {"request": request})

@app.get("/document-list", response_class=HTMLResponse)
async def read_document_list(request: Request):
    """결제 문서 목록 페이지"""
    return templates.TemplateResponse("document-list.html", {"request": request})

@app.get("/api/payment-documents")
async def get_payment_documents():
    """결제 문서 목록 조회 API (결제 관련만)"""
    try:
        # 결제 관련 문서 분류 코드들
        payment_classes = ['A123', 'A109', 'A125', 'A126', 'A116', 'A101', 'A102']
        
        # 여기서 실제 DB 조회 로직 구현
        # 지금은 샘플 데이터 반환
        sample_documents = [
            {
                "APPV_DOC_CODE": "132304",
                "DOC_CLASS_CODE": "A123", 
                "DOC_CLASS_NM": "품의서(비용지출)_2026",
                "TITLE": "AWS 12 월건",
                "REG_DATE": "2026-01-14-10-36",
                "PRS_NM": "강영보",
                "T_STAT": "1",  # 진행중
                "T_STAT_NM": "진행중"
            },
            {
                "APPV_DOC_CODE": "132214",
                "DOC_CLASS_CODE": "A123",
                "DOC_CLASS_NM": "품의서(비용지출)_2026", 
                "TITLE": "AWS 12월건",
                "REG_DATE": "2026-01-13-15-20",
                "PRS_NM": "홍길동",
                "T_STAT": "5",  # 완결
                "T_STAT_NM": "완결"
            },
            {
                "APPV_DOC_CODE": "132181",
                "DOC_CLASS_CODE": "A123",
                "DOC_CLASS_NM": "품의서(비용지출)_2026",
                "TITLE": "AWS 12 월건",
                "REG_DATE": "2026-01-12-09-15",
                "PRS_NM": "김철수",
                "T_STAT": "1",
                "T_STAT_NM": "진행중"
            }
        ]
        
        # 결제 문서만 필터링
        payment_docs = [doc for doc in sample_documents if doc["DOC_CLASS_CODE"] in payment_classes]
        
        return JSONResponse(content={
            "status": "success",
            "data": payment_docs,
            "payment_classes": payment_classes
        }, status_code=200)
        
    except Exception as e:
        return JSONResponse(content={
            "status": "error", 
            "message": f"결제 문서 목록 조회 중 오류 발생: {str(e)}"
        }, status_code=500)

@app.get("/document-select", response_class=HTMLResponse)
async def read_document_select(request: Request):
    """결제 문서 선택 페이지"""
    return templates.TemplateResponse("document-select.html", {"request": request})

@app.get("/document-input", response_class=HTMLResponse)
async def read_document_input(request: Request):
    return templates.TemplateResponse("document-input.html", {"request": request})

@app.post("/api/document")
async def save_document(request: Request):
    """문서 저장 API"""
    try:
        form = await request.form()
        
        # 파일 처리
        files = {}
        for i in range(1, 4):
            file_key = f"file{i}"
            if file_key in form:
                files[file_key] = form[file_key]
        
        # 문서 분류에 따른 처리
        doc_class = form.get("docClass", "")
        
        if doc_class == "W001":
            # 워크스페이스 요청서 처리
            return await save_workspace_request(form, files)
        else:
            # 일반 문서 처리 (기존 로직)
            return await save_general_document(form, files)
        
    except Exception as e:
        return JSONResponse(content={
            "status": "error", 
            "message": f"문서 저장 중 오류 발생: {str(e)}"
        }, status_code=500)

async def save_workspace_request(form, files):
    """워크스페이스 요청서 전용 저장 처리"""
    try:
        # 워크스페이스 관련 데이터 추출
        ws_data = {
            "docCode": form.get("docCode", ""),
            "docClass": form.get("docClass", ""),
            "title": form.get("p_TITLE", ""),
            "requestType": form.get("wsRequestType", ""),
            "users": form.get("wsUsers", ""),
            "startDate": form.get("wsStartDate", ""),
            "endDate": form.get("wsEndDate", ""),
            "content": form.get("wsContent", ""),
            "purpose": form.get("wsPurpose", ""),
            "notes": form.get("wsNotes", ""),
            "expectedDate": form.get("wsExpectedDate", ""),
            "pyn": form.get("p_PYN", "2"),
        }
        
        # 결재자 처리
        approvers = form.getlist("user_id[]")
        agreements = form.getlist("user_id2[]")
        references = form.getlist("user_id3[]")
        
        # 워크스페이스 요청 데이터 검증
        if not ws_data["requestType"]:
            return JSONResponse(content={
                "status": "error", 
                "message": "요청 종류를 선택해주세요."
            }, status_code=400)
        
        if not ws_data["users"].strip():
            return JSONResponse(content={
                "status": "error", 
                "message": "사용자를 입력해주세요."
            }, status_code=400)
        
        if not ws_data["content"].strip():
            return JSONResponse(content={
                "status": "error", 
                "message": "요청 내용을 입력해주세요."
            }, status_code=400)
        
        # 여기서 실제 DB 저장 로직 구현
        # 지금은 성공 응답만 반환
        return JSONResponse(content={
            "status": "success", 
            "message": "워크스페이스 요청서가 저장되었습니다.",
            "data": ws_data,
            "approvers": approvers,
            "agreements": agreements,
            "references": references
        }, status_code=200)
        
    except Exception as e:
        return JSONResponse(content={
            "status": "error", 
            "message": f"워크스페이스 요청서 저장 중 오류 발생: {str(e)}"
        }, status_code=500)

async def save_general_document(form, files):
    """일반 문서 저장 처리"""
    try:
        # 기본 데이터 추출
        doc_data = {
            "docCode": form.get("docCode", ""),
            "docClass": form.get("docClass", ""),
            "title": form.get("p_TITLE", ""),
            "contents": form.get("p_CONTENTS", ""),
            "f1brif": form.get("p_F1BRIF", ""),
            "f2brif": form.get("p_F2BRIF", ""),
            "f3brif": form.get("p_F3BRIF", ""),
            "etc": form.get("p_ETC", ""),
            "etc1": form.get("ETC1", ""),
            "etc2": form.get("ETC2", ""),
            "etc3": form.get("ETC3", ""),
            "etc4": form.get("ETC4", ""),
            "pyn": form.get("p_PYN", "2"),
        }
        
        # 결재자 처리
        approvers = form.getlist("user_id[]")
        agreements = form.getlist("user_id2[]")
        references = form.getlist("user_id3[]")
        appv_links = form.getlist("APPV_LINK[]")
        
        # 여기서 실제 DB 저장 로직 구현
        # 지금은 성공 응답만 반환
        return JSONResponse(content={
            "status": "success", 
            "message": "문서가 저장되었습니다.",
            "data": doc_data,
            "approvers": approvers,
            "agreements": agreements,
            "references": references,
            "appv_links": appv_links
        }, status_code=200)
        
    except Exception as e:
        return JSONResponse(content={
            "status": "error", 
            "message": f"문서 저장 중 오류 발생: {str(e)}"
        }, status_code=500)

@app.get("/api/document/{doc_code}")
async def get_document(doc_code: str):
    """문서 조회 API"""
    try:
        # 여기서 실제 DB 조회 로직 구현
        # 지금은 샘플 데이터 반환
        sample_data = {
            "APPV_DOC_CODE": doc_code,
            "DOC_CLASS_CODE": "A123",
            "TITLE": "AWS 12 월건",
            "CONTENTS": "<p>AWS 월간 비용 청구서 내용</p>",
            "FILE1_BRIF": "12이용내역서",
            "FILE2_BRIF": "12세금계산서",
            "ETC": "",
            "ETC1": "",
            "ETC2": "",
            "ETC3": "",
            "ETC4": ""
        }
        
        return JSONResponse(content={
            "status": "success",
            "data": sample_data
        }, status_code=200)
        
    except Exception as e:
        return JSONResponse(content={
            "status": "error", 
            "message": f"문서 조회 중 오류 발생: {str(e)}"
        }, status_code=500)

@app.delete("/api/document/{doc_code}")
async def delete_document(doc_code: str):
    """문서 삭제 API"""
    try:
        # 여기서 실제 DB 삭제 로직 구현
        return JSONResponse(content={
            "status": "success",
            "message": "문서가 삭제되었습니다."
        }, status_code=200)
        
    except Exception as e:
        return JSONResponse(content={
            "status": "error", 
            "message": f"문서 삭제 중 오류 발생: {str(e)}"
        }, status_code=500)

@app.get("/api/workspace-requests")
async def get_workspace_requests():
    """워크스페이스 요청서 목록 조회 API"""
    try:
        # 여기서 실제 DB 조회 로직 구현
        # 지금은 샘플 데이터 반환
        sample_requests = [
            {
                "APPV_DOC_CODE": "WS001",
                "DOC_CLASS_CODE": "W001",
                "DOC_CLASS_NM": "워크스페이스 요청서",
                "TITLE": "신규 워크스페이스 생성 요청",
                "REG_DATE": "2026-01-15-09-30",
                "PRS_NM": "홍길동",
                "T_STAT": "1",
                "T_STAT_NM": "진행중",
                "REQUEST_TYPE": "new",
                "USERS": "김철수, 이영희, 박민수",
                "START_DATE": "2026-01-15",
                "END_DATE": "",
                "EXPECTED_DATE": "2026-01-31"
            },
            {
                "APPV_DOC_CODE": "WS002", 
                "DOC_CLASS_CODE": "W001",
                "DOC_CLASS_NM": "워크스페이스 요청서",
                "TITLE": "접근 권한 요청",
                "REG_DATE": "2026-01-14-14-20",
                "PRS_NM": "김철수",
                "T_STAT": "5",
                "T_STAT_NM": "완결",
                "REQUEST_TYPE": "access",
                "USERS": "박민수",
                "START_DATE": "2026-01-14",
                "END_DATE": "",
                "EXPECTED_DATE": "2026-01-20"
            }
        ]
        
        return JSONResponse(content={
            "status": "success",
            "data": sample_requests
        }, status_code=200)
        
    except Exception as e:
        return JSONResponse(content={
            "status": "error", 
            "message": f"워크스페이스 요청서 목록 조회 중 오류 발생: {str(e)}"
        }, status_code=500)

@app.get("/api/documents")
async def get_documents():
    """문서 목록 조회 API"""
    try:
        # 여기서 실제 DB 조회 로직 구현
        # 지금은 샘플 데이터 반환
        sample_documents = [
            {
                "APPV_DOC_CODE": "132304",
                "DOC_CLASS_CODE": "A123", 
                "TITLE": "AWS 12 월건",
                "REG_DATE": "2026-01-14-10-36",
                "PRS_NM": "강영보"
            },
            {
                "APPV_DOC_CODE": "132214",
                "DOC_CLASS_CODE": "A123",
                "TITLE": "AWS 12월건", 
                "REG_DATE": "2026-01-13-15-20",
                "PRS_NM": "홍길동"
            }
        ]
        
        return JSONResponse(content={
            "status": "success",
            "data": sample_documents
        }, status_code=200)
        
    except Exception as e:
        return JSONResponse(content={
            "status": "error", 
            "message": f"문서 목록 조회 중 오류 발생: {str(e)}"
        }, status_code=500)

@app.post("/simulate-worklog") # New endpoint for simulation
async def simulate_worklog_ai(worklog_request: AIWorkLogRequest):
    if not ANTHROPIC_API_KEY or ANTHROPIC_API_KEY == "YOUR_ANTHROPIC_API_KEY":
        raise HTTPException(status_code=500, detail="Anthropic API Key is not configured on the server.")

    pjwt_date_formatted = worklog_request.pjwtDate.replace('-', '')

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        system_prompt = get_claude_system_prompt()
        user_message = worklog_request.contents[0] if worklog_request.contents else ""

        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message}
            ]
        )

        json_text = message.content[0].text.strip()

        # JSON 파싱 전 응답 확인
        try:
            ai_details_raw = json.loads(json_text)
        except json.JSONDecodeError as json_err:
            raise HTTPException(status_code=500, detail=f"JSON parsing failed. AI Response: {json_text[:500]}")

        work_details = [WorkLogDetail(**detail) for detail in ai_details_raw]

        generated_queries = generate_oracle_queries(worklog_request, work_details, pjwt_date_formatted)

        return JSONResponse(content={"message": "쿼리가 성공적으로 생성되었습니다.", "queries": generated_queries, "work_details": [d.model_dump() for d in work_details]}, status_code=200)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI processing or query generation failed: {e}")

@app.post("/worklog") # Original endpoint for actual DB execution
async def save_worklog_ai(worklog_request: AIWorkLogRequest):
    if not ANTHROPIC_API_KEY or ANTHROPIC_API_KEY == "YOUR_ANTHROPIC_API_KEY":
        raise HTTPException(status_code=500, detail="Anthropic API Key is not configured on the server.")
    if not oracle_pool:
        raise HTTPException(status_code=500, detail="Oracle database connection is not available.")

    pjwt_date_formatted = worklog_request.pjwtDate.replace('-', '')

    # 1. Get structured data from Claude AI
    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        system_prompt = get_claude_system_prompt()
        user_message = worklog_request.contents[0] if worklog_request.contents else ""

        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message}
            ]
        )

        json_text = message.content[0].text.strip()

        # JSON 파싱 전 응답 확인
        try:
            ai_details_raw = json.loads(json_text)
        except json.JSONDecodeError as json_err:
            raise HTTPException(status_code=500, detail=f"JSON parsing failed. AI Response: {json_text[:500]}")

        work_details = [WorkLogDetail(**detail) for detail in ai_details_raw]

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI processing failed: {e}")

    # 2. Proceed with the existing database logic
    connection = None
    try:
        connection = oracle_pool.acquire()
        cursor = connection.cursor()

        # 1단계: MERGE headers (외래키 제약조건 때문에 먼저 처리)
        unique_project_codes = {detail.pjwCode for detail in work_details}
        # T_TIME 계산: 각 프로젝트별 시간 수 계산
        project_time_counts = {}
        for detail in work_details:
            time_to_add = 0.5 if detail.is_30min else 1.0
            project_time_counts[detail.pjwCode] = project_time_counts.get(detail.pjwCode, 0) + time_to_add

        sql_merge_header = """
            MERGE INTO PROJECT_WORK_TIME_H h
            USING (SELECT :pjwt_date AS PJWT_DATE, :pjwt_stcode AS PJWT_STCODE, :pjw_code AS PJW_CODE, :t_time AS T_TIME FROM DUAL) s
            ON (h.PJWT_DATE = s.PJWT_DATE AND h.PJWT_STCODE = s.PJWT_STCODE AND h.PJW_CODE = s.PJW_CODE)
            WHEN MATCHED THEN
                UPDATE SET h.T_TIME = s.T_TIME, h.REG_STCODE = s.PJWT_STCODE, h.REG_DATE = SYSDATE
            WHEN NOT MATCHED THEN
                INSERT (PJWT_DATE, PJW_CODE, PJWT_STCODE, T_TIME, PJWT_PLAN_MEMO, PJWT_ETC_MEMO, FILECODE, REG_STCODE, REG_DATE, REG_ISTCODE, REG_IDATE, CONFIRM_YN, CONFIRM_STCODE, CONFIRM_DATE)
                VALUES (:pjwt_date, :pjw_code, :pjwt_stcode, :t_time, NULL, NULL, NULL, :pjwt_stcode, SYSDATE, :pjwt_stcode, SYSDATE, 'N', NULL, NULL)
        """
        header_data_to_insert = [
            {
                "pjwt_date": pjwt_date_formatted,
                "pjwt_stcode": worklog_request.pjwtStcode,
                "pjw_code": pjw_code,
                "t_time": project_time_counts.get(pjw_code, 0)
            } for pjw_code in unique_project_codes
        ]

        if header_data_to_insert:
            cursor.executemany(sql_merge_header, header_data_to_insert)

        # 2단계: MERGE details (헤더가 있어야 INSERT 가능)
        sql_merge_details = """
            MERGE INTO PROJECT_WORK_TIME_D d
            USING (SELECT :pjwt_date AS PJWT_DATE, :pjwt_stcode AS PJWT_STCODE, :pjw_code AS PJW_CODE, :pjwt_time AS PJWT_TIME FROM DUAL) s
            ON (d.PJWT_DATE = s.PJWT_DATE AND d.PJWT_STCODE = s.PJWT_STCODE AND d.PJW_CODE = s.PJW_CODE AND d.PJWT_TIME = s.PJWT_TIME)
            WHEN MATCHED THEN
                UPDATE SET PJWT_CONTENT = :pjwt_content, PJWT_TYPE = :pjwt_type, REG_ISTCODE = :pjwt_stcode, ACTUAL_TIME = :actual_time, IS_30MIN = :is_30min, REG_STCODE = :pjwt_stcode, REG_DATE = SYSDATE
            WHEN NOT MATCHED THEN
                INSERT (PJWT_DATE, PJWT_STCODE, PJW_CODE, PJWT_TIME, PJWT_CONTENT, PJWT_TYPE, REG_ISTCODE, ACTUAL_TIME, IS_30MIN, FILECODE, REG_STCODE, REG_DATE, REG_IDATE, INPUT_PROGRAM)
                VALUES (:pjwt_date, :pjwt_stcode, :pjw_code, :pjwt_time, :pjwt_content, :pjwt_type, :pjwt_stcode, :actual_time, :is_30min, NULL, :pjwt_stcode, SYSDATE, SYSDATE, NULL)
        """
        detail_data_to_insert = [
            {
                "pjwt_date": pjwt_date_formatted,
                "pjwt_stcode": worklog_request.pjwtStcode,
                "pjw_code": detail.pjwCode,
                "pjwt_time": detail.time,
                "pjwt_content": detail.content,
                "pjwt_type": detail.type,
                "actual_time": 0.5 if detail.is_30min else 1.0,
                "is_30min": "Y" if detail.is_30min else None
            }
            for detail in work_details
        ]

        if detail_data_to_insert:
            cursor.executemany(sql_merge_details, detail_data_to_insert)
        
        # 3단계: Deletion logic - details (먼저 삭제, 외래키 때문에)
        if detail_data_to_insert:
            valid_keys = {f"{d['pjw_code']}{d['pjwt_time']}" for d in detail_data_to_insert}
            binds = {f'key{i}': key for i, key in enumerate(valid_keys)}
            if binds:
                in_clause = ", ".join([f":{b}" for b in binds])
                sql_delete_details = f"DELETE FROM PROJECT_WORK_TIME_D WHERE PJWT_DATE = :pjwt_date AND PJWT_STCODE = :pjwt_stcode AND PJW_CODE || PJWT_TIME NOT IN ({in_clause})"
                delete_params = {'pjwt_date': pjwt_date_formatted, 'pjwt_stcode': worklog_request.pjwtStcode, **binds}
                cursor.execute(sql_delete_details, delete_params)
        else:
            # 데이터가 없으면 모두 삭제 (D 먼저)
            cursor.execute("DELETE FROM PROJECT_WORK_TIME_D WHERE PJWT_DATE = :1 AND PJWT_STCODE = :2", [pjwt_date_formatted, worklog_request.pjwtStcode])

        # 4단계: Deletion logic - headers (나중에 삭제)
        if header_data_to_insert:
            valid_projects = {f"{d['pjw_code']}" for d in header_data_to_insert}
            binds_proj = {f'proj{i}': key for i, key in enumerate(valid_projects)}
            if binds_proj:
                in_clause_proj = ", ".join([f":{b}" for b in binds_proj])
                sql_delete_header = f"DELETE FROM PROJECT_WORK_TIME_H WHERE PJWT_DATE = :pjwt_date AND PJWT_STCODE = :pjwt_stcode AND PJW_CODE NOT IN ({in_clause_proj})"
                delete_header_params = {'pjwt_date': pjwt_date_formatted, 'pjwt_stcode': worklog_request.pjwtStcode, **binds_proj}
                cursor.execute(sql_delete_header, delete_header_params)
        else:
            # 헤더도 모두 삭제
            cursor.execute("DELETE FROM PROJECT_WORK_TIME_H WHERE PJWT_DATE = :1 AND PJWT_STCODE = :2", [pjwt_date_formatted, worklog_request.pjwtStcode])

        connection.commit()
        return JSONResponse(content={"message": f"Claude AI가 생성한 {len(work_details)}개의 업무 내용이 처리되었습니다."}, status_code=200)

    except oracledb.Error as e:
        if connection: connection.rollback()
        raise HTTPException(status_code=500, detail=f"Oracle DB Error: {e}")
    except Exception as e:
        if connection: connection.rollback()
        raise HTTPException(status_code=500, detail=f"Server Error: {e}")
    finally:
        if connection and oracle_pool:
            oracle_pool.release(connection)

@app.get("/tables")
async def list_tables():
    """사용 가능한 테이블 목록 조회"""
    if not oracle_pool:
        return JSONResponse(status_code=500, content={"status": "error", "message": "Oracle pool not initialized"})

    connection = None
    try:
        connection = oracle_pool.acquire()
        cursor = connection.cursor()

        # 테이블 목록 조회
        cursor.execute("""
            SELECT table_name
            FROM user_tables
            WHERE table_name LIKE '%WORK%' OR table_name LIKE '%PRS%' OR table_name LIKE '%PROJECT%'
            ORDER BY table_name
        """)
        tables = cursor.fetchall()

        cursor.close()

        return JSONResponse(content={
            "status": "success",
            "tables": [row[0] for row in tables]
        })

    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "error": str(e)})
    finally:
        if connection and oracle_pool:
            oracle_pool.release(connection)

@app.post("/execute-queries")
async def execute_queries(request: dict):
    """생성된 쿼리들을 실제 DB에 실행"""
    if not oracle_pool:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Oracle connection pool is not initialized"
            }
        )

    queries = request.get("queries", [])
    if not queries:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "No queries provided"}
        )

    connection = None
    try:
        connection = oracle_pool.acquire()
        cursor = connection.cursor()

        executed_count = 0
        for query in queries:
            cursor.execute(query)
            executed_count += 1

        connection.commit()
        cursor.close()

        return JSONResponse(
            content={
                "status": "success",
                "message": f"{executed_count}개의 쿼리가 성공적으로 실행되었습니다."
            }
        )

    except cx_Oracle.Error as e:
        if connection:
            connection.rollback()
        error_obj, = e.args
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Query execution failed",
                "error": str(error_obj.message) if hasattr(error_obj, 'message') else str(e)
            }
        )

    except Exception as e:
        if connection:
            connection.rollback()
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Unexpected error",
                "error": str(e)
            }
        )

    finally:
        if connection and oracle_pool:
            oracle_pool.release(connection)

@app.post("/delete-worklog")
async def delete_worklog(request: dict):
    """특정 날짜의 업무 데이터 삭제"""
    if not oracle_pool:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Oracle connection pool is not initialized"
            }
        )

    pjwt_date = request.get("pjwtDate", "").replace('-', '')
    pjwt_stcode = request.get("pjwtStcode", "")

    if not pjwt_date or not pjwt_stcode:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "pjwtDate and pjwtStcode are required"}
        )

    connection = None
    try:
        connection = oracle_pool.acquire()
        cursor = connection.cursor()

        # 상세 데이터 삭제
        cursor.execute(
            "DELETE FROM PROJECT_WORK_TIME_D WHERE PJWT_DATE = :1 AND PJWT_STCODE = :2",
            [pjwt_date, pjwt_stcode]
        )
        detail_count = cursor.rowcount

        # 헤더 데이터 삭제
        cursor.execute(
            "DELETE FROM PROJECT_WORK_TIME_H WHERE PJWT_DATE = :1 AND PJWT_STCODE = :2",
            [pjwt_date, pjwt_stcode]
        )
        header_count = cursor.rowcount

        connection.commit()
        cursor.close()

        return JSONResponse(
            content={
                "status": "success",
                "message": f"삭제 완료: 상세 {detail_count}건, 헤더 {header_count}건"
            }
        )

    except cx_Oracle.Error as e:
        if connection:
            connection.rollback()
        error_obj, = e.args
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Delete failed",
                "error": str(error_obj.message) if hasattr(error_obj, 'message') else str(e)
            }
        )

    except Exception as e:
        if connection:
            connection.rollback()
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Unexpected error",
                "error": str(e)
            }
        )

    finally:
        if connection and oracle_pool:
            oracle_pool.release(connection)

@app.get("/analyze-employee/{employee_id}")
async def analyze_employee_worklog(employee_id: str):
    """특정 사원의 업무 등록 데이터 분석 - 쿼리 검증"""
    if not oracle_pool:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Oracle connection pool is not initialized"
            }
        )

    connection = None
    try:
        connection = oracle_pool.acquire()
        cursor = connection.cursor()

        # 1. 최근 업무 등록 데이터 조회 (Header) - 모든 컬럼 조회로 변경
        cursor.execute("""
            SELECT *
            FROM PROJECT_WORK_TIME_H
            WHERE PJWT_STCODE = :emp_id
            AND ROWNUM <= 10
            ORDER BY PJWT_DATE DESC
        """, {'emp_id': employee_id})
        
        # 컬럼명을 동적으로 가져와 딕셔너리 리스트로 변환
        h_column_names = [desc[0].lower() for desc in cursor.description]
        recent_headers_raw = cursor.fetchall()
        recent_headers = []
        for row in recent_headers_raw:
            row_dict = {}
            for i, value in enumerate(row):
                # 날짜/시간 객체는 문자열로 변환
                if hasattr(value, 'isoformat'):
                    row_dict[h_column_names[i]] = str(value)
                else:
                    row_dict[h_column_names[i]] = value
            recent_headers.append(row_dict)

        # 3. 최근 업무 상세 데이터 조회 (Detail)
        cursor.execute("""
            SELECT PJWT_DATE, PJWT_STCODE, PJW_CODE, PJWT_TIME, PJWT_CONTENT, PJWT_TYPE
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_STCODE = :emp_id
            AND ROWNUM <= 20
            ORDER BY PJWT_DATE DESC, PJWT_TIME
        """, {'emp_id': employee_id})
        recent_details = cursor.fetchall()

        # 4. 사용 중인 프로젝트 코드 분석
        cursor.execute("""
            SELECT DISTINCT PJW_CODE, COUNT(*) as cnt
            FROM PROJECT_WORK_TIME_H
            WHERE PJWT_STCODE = :emp_id
            GROUP BY PJW_CODE
            ORDER BY cnt DESC
        """, {'emp_id': employee_id})
        project_codes = cursor.fetchall()

        # 5. 샘플 쿼리 생성 (고정값 포함)
        sample_date = "20251204"  # 오늘 날짜 기준
        sample_project_code = "003243"  # 고정 프로젝트 코드 (실제 존재하는 코드)
        sample_time = 8.5 # 샘플 총 시간 (08:30~11, 13~17 = 8.5시간)

        sample_query = f"""
-- 업무 상세 등록 (MERGE) - 예시 1건 (30분)
MERGE INTO PROJECT_WORK_TIME_D d
USING (SELECT '{sample_date}' AS PJWT_DATE, '{employee_id}' AS PJWT_STCODE,
              '{sample_project_code}' AS PJW_CODE, '08' AS PJWT_TIME FROM DUAL) s
ON (d.PJWT_DATE = s.PJWT_DATE AND d.PJWT_STCODE = s.PJWT_STCODE
    AND d.PJW_CODE = s.PJW_CODE AND d.PJWT_TIME = s.PJWT_TIME)
WHEN MATCHED THEN
    UPDATE SET PJWT_CONTENT = '샘플 30분 업무', PJWT_TYPE = 'J404', REG_ISTCODE = '{employee_id}', ACTUAL_TIME = 0.5, IS_30MIN = 'Y', REG_STCODE = '{employee_id}', REG_DATE = SYSDATE
WHEN NOT MATCHED THEN
    INSERT (PJWT_DATE, PJWT_STCODE, PJW_CODE, PJWT_TIME, PJWT_CONTENT, PJWT_TYPE, REG_ISTCODE, ACTUAL_TIME, IS_30MIN, FILECODE, REG_STCODE, REG_DATE, REG_IDATE, INPUT_PROGRAM)
    VALUES ('{sample_date}', '{employee_id}', '{sample_project_code}', '08', '샘플 30분 업무', 'J404', '{employee_id}', 0.5, 'Y', NULL, '{employee_id}', SYSDATE, SYSDATE, NULL);

-- 업무 헤더 등록 (MERGE) - v2
MERGE INTO PROJECT_WORK_TIME_H H
USING (
    SELECT
        '{sample_date}' AS PJWT_DATE,
        '{sample_project_code}' AS PJW_CODE,
        '{employee_id}' AS PJWT_STCODE,
        {sample_time} AS T_TIME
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
"""

        cursor.close()

        return JSONResponse(
            content={
                "status": "success",
                "message": "Employee worklog analysis completed",
                "data": {
                    "employee_id": employee_id,
                    "recent_headers": recent_headers, # 수정된 부분
                    "recent_details": [
                        {
                            "date": str(row[0]),
                            "emp_code": row[1],
                            "project_code": row[2],
                            "time": row[3],
                            "content": row[4],
                            "type": row[5]
                        } for row in recent_details
                    ],
                    "project_codes_used": [
                        {
                            "project_code": row[0],
                            "usage_count": row[1]
                        } for row in project_codes
                    ],
                    "sample_query": sample_query,
                    "fixed_values": {
                        "employee_id": employee_id,
                        "project_code": sample_project_code,
                        "work_type": "1"
                    }
                }
            }
        )

    except cx_Oracle.Error as e:
        error_obj, = e.args
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Database query failed",
                "error_code": error_obj.code if hasattr(error_obj, 'code') else "Unknown",
                "error_message": str(error_obj.message) if hasattr(error_obj, 'message') else str(e)
            }
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Unexpected error",
                "error": str(e)
            }
        )

    finally:
        if connection and oracle_pool:
            oracle_pool.release(connection)

@app.post("/get-worklog")
async def get_worklog(request: dict):
    """특정 날짜의 업무 데이터 조회"""
    if not oracle_pool:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Oracle connection pool is not initialized"
            }
        )

    pjwt_date = request.get("pjwtDate", "").replace('-', '')
    pjwt_stcode = request.get("pjwtStcode", "")

    if not pjwt_date or not pjwt_stcode:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "pjwtDate and pjwtStcode are required"}
        )

    connection = None
    try:
        connection = oracle_pool.acquire()
        cursor = connection.cursor()

        # 업무 상세 데이터 조회
        cursor.execute("""
            SELECT PJWT_TIME, PJW_CODE, PJWT_CONTENT, PJWT_TYPE, IS_30MIN, ACTUAL_TIME
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_DATE = :1 AND PJWT_STCODE = :2
            ORDER BY PJWT_TIME
        """, [pjwt_date, pjwt_stcode])

        details = cursor.fetchall()
        cursor.close()

        if not details:
            return JSONResponse(
                content={
                    "status": "success",
                    "message": "데이터가 없습니다.",
                    "work_details": []
                }
            )

        work_details = []
        for row in details:
            work_details.append({
                "time": row[0],
                "pjwCode": row[1],
                "content": row[2],
                "type": row[3],
                "is_30min": True if row[4] == 'Y' else False,
                "actual_time": float(row[5]) if row[5] else 1.0
            })

        return JSONResponse(
            content={
                "status": "success",
                "message": f"{len(work_details)}건의 업무 내역을 조회했습니다.",
                "work_details": work_details
            }
        )

    except cx_Oracle.Error as e:
        error_obj, = e.args
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Database query failed",
                "error": str(error_obj.message) if hasattr(error_obj, 'message') else str(e)
            }
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Unexpected error",
                "error": str(e)
            }
        )

    finally:
        if connection and oracle_pool:
            oracle_pool.release(connection)

@app.get("/mysql-tables")
async def get_mysql_tables():
    """MySQL posbankintra 테이블 확인"""
    try:
        conn = mysql_connector.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            ssl_disabled=True
        )
        cursor = conn.cursor()

        # 테이블 목록
        cursor.execute("SHOW TABLES")
        tables = [row[0] for row in cursor.fetchall()]

        # 문서 관련 테이블 구조
        doc_tables = {}
        for table in tables:
            if 'doc' in table.lower() or 'appv' in table.lower() or 'document' in table.lower():
                cursor.execute(f"DESCRIBE {table}")
                columns = cursor.fetchall()
                doc_tables[table] = [
                    {
                        'Field': col[0],
                        'Type': col[1],
                        'Null': col[2],
                        'Key': col[3],
                        'Default': col[4],
                        'Extra': col[5]
                    } for col in columns
                ]

        cursor.close()
        conn.close()

        return JSONResponse(content={
            "status": "success",
            "all_tables": tables,
            "document_tables": doc_tables
        })
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

@app.get("/dbtest")
async def test_database_connection():
    """Oracle 데이터베이스 연결 테스트 엔드포인트"""
    if not oracle_pool:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Oracle connection pool is not initialized"
            }
        )

    connection = None
    try:
        connection = oracle_pool.acquire()
        cursor = connection.cursor()

        # 데이터베이스 버전 확인
        cursor.execute("SELECT * FROM v$version WHERE ROWNUM = 1")
        version = cursor.fetchone()

        # 현재 시간 확인
        cursor.execute("SELECT SYSDATE FROM DUAL")
        current_time = cursor.fetchone()

        # 테이블 개수 확인
        cursor.execute("SELECT COUNT(*) FROM user_tables")
        table_count = cursor.fetchone()

        cursor.close()

        return JSONResponse(
            content={
                "status": "success",
                "message": "Oracle database connection successful",
                "data": {
                    "version": version[0] if version else "Unknown",
                    "current_time": str(current_time[0]) if current_time else "Unknown",
                    "table_count": table_count[0] if table_count else 0,
                    "connection_info": {
                        "host": ORACLE_DSN.split(':')[0] if ':' in ORACLE_DSN else "Unknown",
                        "user": ORACLE_USER
                    }
                }
            }
        )

    except cx_Oracle.Error as e:
        error_obj, = e.args
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Database connection failed",
                "error_code": error_obj.code if hasattr(error_obj, 'code') else "Unknown",
                "error_message": str(error_obj.message) if hasattr(error_obj, 'message') else str(e)
            }
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Unexpected error",
                "error": str(e)
            }
        )

    finally:
        if connection and oracle_pool:
            oracle_pool.release(connection)

@app.post("/get-monthly-worklog")
async def get_monthly_worklog(request: dict):
    """월간 업무 데이터 조회 - 날짜별로 그룹화"""
    if not oracle_pool:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Oracle connection pool is not initialized"
            }
        )

    emp_code = request.get("empCode", "")
    start_date = request.get("startDate", "").replace('-', '')
    end_date = request.get("endDate", "").replace('-', '')

    if not emp_code or not start_date or not end_date:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "empCode, startDate, endDate are required"}
        )

    connection = None
    try:
        connection = oracle_pool.acquire()
        cursor = connection.cursor()

        # 월간 업무 상세 데이터 조회
        cursor.execute("""
            SELECT PJWT_DATE, PJWT_TIME, PJW_CODE, PJWT_CONTENT, PJWT_TYPE,
                   NVL(ACTUAL_TIME, 1.0) as ACTUAL_TIME, IS_30MIN
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_STCODE = :emp_code
              AND PJWT_DATE BETWEEN :start_date AND :end_date
            ORDER BY PJWT_DATE, PJWT_TIME
        """, {
            'emp_code': emp_code,
            'start_date': start_date,
            'end_date': end_date
        })

        details = cursor.fetchall()
        cursor.close()

        # 날짜별로 그룹화
        from collections import defaultdict
        grouped_data = defaultdict(list)

        for row in details:
            # 날짜 포맷 변환: YYYYMMDD -> YYYY-MM-DD
            date_str = str(row[0])
            formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"

            grouped_data[formatted_date].append({
                "time": row[1],
                "project_code": row[2],
                "content": row[3],
                "type": row[4],
                "actual_time": float(row[5]),
                "is_30min": True if row[6] == 'Y' else False
            })

        return JSONResponse(
            content={
                "status": "success",
                "message": f"{len(grouped_data)}일의 업무 내역을 조회했습니다.",
                "data": dict(grouped_data)
            }
        )

    except cx_Oracle.Error as e:
        error_obj, = e.args
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Database query failed",
                "error": str(error_obj.message) if hasattr(error_obj, 'message') else str(e)
            }
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Unexpected error",
                "error": str(e)
            }
        )

    finally:
        if connection and oracle_pool:
            oracle_pool.release(connection)

@app.post("/get-weekly-report")
async def get_weekly_report(request: dict):
    """주간 업무 데이터 조회"""
    if not oracle_pool:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Oracle connection pool is not initialized"
            }
        )

    emp_code = request.get("empCode", "")
    start_date = request.get("startDate", "").replace('-', '')
    end_date = request.get("endDate", "").replace('-', '')

    if not emp_code or not start_date or not end_date:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "empCode, startDate, endDate are required"}
        )

    connection = None
    try:
        connection = oracle_pool.acquire()
        cursor = connection.cursor()

        # 주간 업무 상세 데이터 조회
        cursor.execute("""
            SELECT PJWT_DATE, PJWT_TIME, PJW_CODE, PJWT_CONTENT, PJWT_TYPE,
                   NVL(ACTUAL_TIME, 1.0) as ACTUAL_TIME
            FROM PROJECT_WORK_TIME_D
            WHERE PJWT_STCODE = :emp_code
              AND PJWT_DATE BETWEEN :start_date AND :end_date
            ORDER BY PJWT_DATE, PJWT_TIME
        """, {
            'emp_code': emp_code,
            'start_date': start_date,
            'end_date': end_date
        })

        details = cursor.fetchall()
        cursor.close()

        weekly_data = []
        for row in details:
            # 날짜 포맷 변환: YYYYMMDD -> YYYY-MM-DD
            date_str = str(row[0])
            formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"

            weekly_data.append({
                "date": formatted_date,
                "time": row[1],
                "project_code": row[2],
                "content": row[3],
                "type": row[4],
                "actual_time": float(row[5])
            })

        return JSONResponse(
            content={
                "status": "success",
                "message": f"{len(weekly_data)}건의 업무 내역을 조회했습니다.",
                "data": weekly_data
            }
        )

    except cx_Oracle.Error as e:
        error_obj, = e.args
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Database query failed",
                "error": str(error_obj.message) if hasattr(error_obj, 'message') else str(e)
            }
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Unexpected error",
                "error": str(e)
            }
        )

    finally:
        if connection and oracle_pool:
            oracle_pool.release(connection)

@app.post("/download-weekly-excel")
async def download_weekly_excel(request: dict):
    """주간 업무 데이터를 엑셀 파일로 다운로드"""
    try:
        emp_name = request.get("empName", "")
        data = request.get("data", [])

        if not data:
            raise HTTPException(status_code=400, detail="No data provided")

        # xlwt를 사용하여 엑셀 파일 생성
        workbook = xlwt.Workbook(encoding='utf-8')
        worksheet = workbook.add_sheet('업무보고')

        # 헤더 스타일
        header_style = xlwt.XFStyle()
        header_font = xlwt.Font()
        header_font.bold = True
        header_style.font = header_font

        # 헤더 작성
        headers = ['날짜', '시간', '프로젝트', '업무 내용', '소요시간']
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_style)

        # 데이터 작성
        for row_idx, row_data in enumerate(data, start=1):
            worksheet.write(row_idx, 0, row_data.get('date', ''))
            worksheet.write(row_idx, 1, f"{row_data.get('time', '')}:00")
            worksheet.write(row_idx, 2, row_data.get('project_code', ''))
            worksheet.write(row_idx, 3, row_data.get('content', ''))
            worksheet.write(row_idx, 4, f"{row_data.get('actual_time', 1.0)}시간")

        # 컬럼 너비 조정
        worksheet.col(0).width = 3000  # 날짜
        worksheet.col(1).width = 2000  # 시간
        worksheet.col(2).width = 3000  # 프로젝트
        worksheet.col(3).width = 10000  # 업무 내용
        worksheet.col(4).width = 3000  # 소요시간

        # 메모리에 엑셀 파일 저장
        output = io.BytesIO()
        workbook.save(output)
        excel_data = output.getvalue()  # bytes로 변환
        output.close()  # BytesIO 명시적으로 닫기

        # 파일명 생성
        filename = f"전산팀_업무보고_{emp_name}.xls"
        encoded_filename = quote(filename)

        # Response 사용 (StreamingResponse 대신)
        from fastapi.responses import Response
        return Response(
            content=excel_data,
            media_type="application/vnd.ms-excel",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}",
                "Content-Length": str(len(excel_data))
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Excel generation failed: {str(e)}")

@app.post("/generate-weekly-report")
async def generate_weekly_report(request: dict):
    """AI로 주간 업무보고서 생성"""
    if not ANTHROPIC_API_KEY or ANTHROPIC_API_KEY == "YOUR_ANTHROPIC_API_KEY":
        raise HTTPException(status_code=500, detail="Anthropic API Key is not configured on the server.")

    try:
        emp_name = request.get("empName", "")
        start_date = request.get("startDate", "")
        end_date = request.get("endDate", "")
        data = request.get("data", [])

        if not data:
            raise HTTPException(status_code=400, detail="No data provided")

        # 날짜별로 그룹화
        from collections import defaultdict
        grouped_by_date = defaultdict(list)
        for item in data:
            grouped_by_date[item['date']].append(item)

        # AI 프롬프트 작성
        work_summary = ""
        for date, items in sorted(grouped_by_date.items()):
            work_summary += f"\n[{date}]\n"
            for item in items:
                work_summary += f"- {item['time']}시: {item['content']}\n"

        system_prompt = """당신은 주간 업무 데이터를 간결하게 요약하는 AI입니다.

**[가장 중요한 규칙 - 업무 통합]**
같은 시스템/프로젝트에 대한 여러 세부 작업은 반드시 하나로 통합하세요!

예시:
입력:
- 쇼핑몰 소프트웨어 요구사항 분석 및 설계 검토
- 쇼핑몰 소프트웨어 기능 추가 개발 작업
- 쇼핑몰 소프트웨어 기능 구현 및 테스트
- 쇼핑몰 소프트웨어 기능 통합 테스트 및 버그 수정

출력:
- 쇼핑몰 기능 개발

입력:
- Oracle 10g Convert 작업 환경 설정 및 준비
- Oracle 10g Convert 작업 - 데이터베이스 스키마 분석
- Oracle 10g Convert 작업 - 테이블 구조 변환
- Oracle 10g Convert 작업 - 데이터 마이그레이션 수행

출력:
- Oracle 10g Convert 작업

**[출력 형식]**
날짜별로 통합된 업무만 나열:

[2024-01-15 (월)]
- 쇼핑몰 기능 개발
- 서버 유지보수

[2024-01-16 (화)]
- Oracle DB 마이그레이션
- 더존 API 오류 처리

**[규칙]**
1. 같은 시스템/프로젝트 관련 업무는 무조건 1개로 통합
2. 업무명은 짧고 간결하게 (10자 이내 권장)
3. "분석", "설계", "개발", "테스트", "검토", "준비" 등의 단계는 생략
"""

        user_message = f"""기간: {start_date} ~ {end_date}

{work_summary}

위 업무들을 날짜별로 정리하되, 같은 시스템/프로젝트 관련 업무는 하나로 통합해서 간결하게 작성해주세요."""

        # Claude AI 호출 (Sonnet 모델 사용 - 비용 절감)
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model="claude-sonnet-4-20250514",  # Sonnet 모델 (저렴하고 빠름)
            max_tokens=3000,
            temperature=0.3
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message}
            ]
        )

        report_text = message.content[0].text.strip()

        # 보고서 헤더 추가
        final_report = f"""━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
               전산팀 주간 업무보고
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

작성자: {emp_name}
보고 기간: {start_date} ~ {end_date}
작성일: {datetime.now().strftime('%Y-%m-%d %H:%M')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{report_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                    (끝)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

        return JSONResponse(
            content={
                "status": "success",
                "message": "업무보고서가 생성되었습니다.",
                "report": final_report
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")

@app.get("/test-excel")
async def test_excel():
    """간단한 엑셀 생성 테스트"""
    try:
        import xlwt
        import io

        workbook = xlwt.Workbook(encoding='utf-8')
        worksheet = workbook.add_sheet('테스트')
        worksheet.write(0, 0, '테스트')

        output = io.BytesIO()
        workbook.save(output)
        output.seek(0)

        return StreamingResponse(
            output,
            media_type="application/vnd.ms-excel",
            headers={
                "Content-Disposition": "attachment; filename=test.xls"
            }
        )
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

@app.post("/download-report-excel")
async def download_report_excel(request: dict):
    """AI 생성 업무보고서를 엑셀 파일로 다운로드 - 원본 형식"""
    try:
        print("=== Excel generation started ===")
        emp_name = request.get("empName", "")
        start_date = request.get("startDate", "")
        end_date = request.get("endDate", "")
        data = request.get("data", [])

        print(f"Emp: {emp_name}, Dates: {start_date} ~ {end_date}, Data count: {len(data)}")

        if not data:
            raise HTTPException(status_code=400, detail="No data provided")

        # xlwt를 사용하여 엑셀 파일 생성
        workbook = xlwt.Workbook(encoding='utf-8')
        worksheet = workbook.add_sheet('주간보고서')

        # --- 스타일 정의 ---
        # 폰트
        header_font = xlwt.Font()
        header_font.bold = True
        
        # 정렬
        align_header = xlwt.Alignment()
        align_header.horz = xlwt.Alignment.HORZ_CENTER
        align_header.vert = xlwt.Alignment.VERT_CENTER
        align_header.wrap = xlwt.Alignment.WRAP_AT_RIGHT

        align_cell_left = xlwt.Alignment()
        align_cell_left.vert = xlwt.Alignment.VERT_TOP
        align_cell_left.wrap = xlwt.Alignment.WRAP_AT_RIGHT
        align_cell_left.indent = 1 # 들여쓰기

        align_cell_center = xlwt.Alignment()
        align_cell_center.horz = xlwt.Alignment.HORZ_CENTER
        align_cell_center.vert = xlwt.Alignment.VERT_CENTER

        # 테두리
        borders = xlwt.Borders()
        borders.left = xlwt.Borders.THIN
        borders.right = xlwt.Borders.THIN
        borders.top = xlwt.Borders.THIN
        borders.bottom = xlwt.Borders.THIN
        
        # 패턴 (헤더 배경색 - 연한 회색)
        header_pattern = xlwt.Pattern()
        header_pattern.pattern = xlwt.Pattern.SOLID_PATTERN
        header_pattern.pattern_fore_colour = xlwt.Style.colour_map['gray25']  # 연한 회색 배경

        # 패턴 (타이틀 배경색 - 회색)
        title_pattern = xlwt.Pattern()
        title_pattern.pattern = xlwt.Pattern.SOLID_PATTERN
        title_pattern.pattern_fore_colour = xlwt.Style.colour_map['gray40']  # 조금 더 진한 회색 배경

        # 헤더 스타일 (테이블 헤더용)
        header_style = xlwt.XFStyle()
        header_style.font = header_font
        header_style.alignment = align_header
        header_style.borders = borders
        header_style.pattern = header_pattern

        # 타이틀 스타일 (제목용 - 회색 배경)
        title_style = xlwt.XFStyle()
        title_font = xlwt.Font()
        title_font.bold = True
        title_font.height = 240  # 폰트 크기 증가
        title_style.font = title_font
        title_style.alignment = align_header
        title_style.borders = borders
        title_style.pattern = title_pattern  # 회색 배경

        # 일반 셀 스타일 (왼쪽 정렬)
        cell_style_left = xlwt.XFStyle()
        cell_style_left.alignment = align_cell_left
        cell_style_left.borders = borders

        # 일반 셀 스타일 (가운데 정렬)
        cell_style_center = xlwt.XFStyle()
        cell_style_center.alignment = align_cell_center
        cell_style_center.borders = borders
        # --- 스타일 정의 끝 ---

        # J1: 전략기획부문 (우측 상단)
        worksheet.write(0, 9, '전략기획부문', header_style)

        # A2~J2: 제목 작성 - 셀 병합 및 회색 배경
        worksheet.write_merge(1, 1, 0, 9, '전산팀 주간 주요 업무', title_style)
        worksheet.row(1).height_mismatch = True
        worksheet.row(1).height = 256 * 2  # 타이틀 행 높이 증가

        # A3~J3: 헤더 작성 (3번 행) - 원본과 동일 (10개 컬럼)
        headers = ['No.', '프로젝트', '업무내용', '목표\n일수', '시작일', '목표일', '달성율', '실제\n소요일', '업무\n담당', '평가(지연사유)']
        # 헤더 행 높이 설정 (가독성 향상)
        worksheet.row(2).height_mismatch = True
        worksheet.row(2).height = 256 * 3  # 2 → 3으로 증가 

        for col, header in enumerate(headers):
            worksheet.write(2, col, header, header_style)

        # 날짜별로 업무 그룹화
        from collections import defaultdict
        grouped_by_date = defaultdict(list)
        for item in data:
            grouped_by_date[item['date']].append(item)

        # 데이터 작성 시작
        current_row = 3
        no = 1

        for date, items in sorted(grouped_by_date.items()):
            # 날짜 포맷팅
            try:
                date_parts = date.split('-')
                formatted_date = f"{date_parts[0][2:]}.{date_parts[1]}.{date_parts[2]}"
            except:
                formatted_date = date

            # 중복 제거 및 비슷한 업무 통합
            contents = [item['content'] for item in items]
            unique_contents = list(dict.fromkeys(contents))
            merged_contents = merge_similar_tasks(unique_contents)

            # 업무 내용을 \n으로 연결하여 한 셀에
            work_summary = '\n'.join(merged_contents)
            project = items[0].get('project_code', '서버')

            # 행 높이 설정 (줄 수에 따라)
            line_count = len(merged_contents)
            worksheet.row(current_row).height_mismatch = True
            worksheet.row(current_row).height = int(256 * max(line_count * 1.2, 1.5))

            # 행 작성 - 날짜별 한 행
            worksheet.write(current_row, 0, no, cell_style_center)
            worksheet.write(current_row, 1, project, cell_style_left)
            worksheet.write(current_row, 2, work_summary, cell_style_left)  # 업무 내용 \n으로 구분
            worksheet.write(current_row, 3, '', cell_style_center)
            worksheet.write(current_row, 4, formatted_date, cell_style_center)
            worksheet.write(current_row, 5, formatted_date, cell_style_center)
            worksheet.write(current_row, 6, '100%', cell_style_center)
            worksheet.write(current_row, 7, '', cell_style_center)
            worksheet.write(current_row, 8, emp_name, cell_style_center)
            worksheet.write(current_row, 9, '', cell_style_left)

            current_row += 1
            no += 1

        # 컬럼 너비 조정 (원본과 동일하게)
        worksheet.col(0).width = 1500   # No.
        worksheet.col(1).width = 3000   # 프로젝트
        worksheet.col(2).width = 15000  # 업무내용
        worksheet.col(3).width = 2000   # 목표일수
        worksheet.col(4).width = 2500   # 시작일
        worksheet.col(5).width = 2500   # 목표일
        worksheet.col(6).width = 2000   # 달성율
        worksheet.col(7).width = 2000   # 실제소요일
        worksheet.col(8).width = 2500   # 업무담당
        worksheet.col(9).width = 4000   # 평가(지연사유)

        # 메모리에 엑셀 파일 저장
        output = io.BytesIO()
        workbook.save(output)
        excel_data = output.getvalue()  # bytes로 변환
        output.close()  # BytesIO 명시적으로 닫기

        # 파일명 생성 (날짜 포맷: YYMMDD)
        start_formatted = start_date.replace('-', '')[2:] if start_date else ''
        end_formatted = end_date.replace('-', '')[2:] if end_date else ''
        filename = f"전산팀_업무보고_{emp_name}_{start_formatted}_{end_formatted}.xls"
        encoded_filename = quote(filename)

        print(f"Excel file created: {filename}, size: {len(excel_data)} bytes")

        # Response 사용 (StreamingResponse 대신)
        from fastapi.responses import Response
        return Response(
            content=excel_data,
            media_type="application/vnd.ms-excel",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}",
                "Content-Length": str(len(excel_data))
            }
        )

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"=== Excel generation ERROR ===\n{error_detail}")
        # Return the full error detail in the HTTP response for debugging
        raise HTTPException(status_code=500, detail=f"Excel generation failed: {error_detail}")

@app.post("/send-to-google-chat")
async def send_to_google_chat(request: dict):
    """구글 챗으로 업무보고 전송"""
    try:
        emp_name = request.get("empName", "")
        start_date = request.get("startDate", "")
        end_date = request.get("endDate", "")
        data = request.get("data", [])

        if not data:
            raise HTTPException(status_code=400, detail="No data provided")

        # 구글 챗 메시지 생성
        message_text = f"📋 주간 업무보고 - {emp_name}\n"
        message_text += f"기간: {start_date} ~ {end_date}\n"
        message_text += f"총 {len(data)}건의 업무\n\n"

        # 날짜별로 그룹화
        from collections import defaultdict
        grouped_by_date = defaultdict(list)
        for item in data:
            grouped_by_date[item['date']].append(item)

        for date, items in sorted(grouped_by_date.items()):
            message_text += f"\n📅 {date}\n"
            for item in items:
                message_text += f"  • {item['time']}:00 - {item['content']} ({item['actual_time']}시간)\n"

        # TODO: 실제 구글 챗 웹훅 URL을 환경변수에서 가져와서 전송
        # GOOGLE_CHAT_WEBHOOK_URL = os.getenv("GOOGLE_CHAT_WEBHOOK_URL")
        # if GOOGLE_CHAT_WEBHOOK_URL:
        #     import requests
        #     response = requests.post(GOOGLE_CHAT_WEBHOOK_URL, json={"text": message_text})
        #     if response.status_code != 200:
        #         raise HTTPException(status_code=500, detail="Failed to send to Google Chat")

        # 현재는 시뮬레이션만 수행
        return JSONResponse(
            content={
                "status": "success",
                "message": "구글 챗 전송이 시뮬레이션되었습니다. (실제 전송을 위해서는 웹훅 URL 설정이 필요합니다)",
                "preview": message_text
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Google Chat sending failed: {str(e)}")

@app.post("/api/documents")
async def get_documents(request: dict):
    """문서 목록 조회 - MySQL"""
    sear_key = request.get("searKey", "TITLE")
    sear_keyword = request.get("searKeyword", "")
    sear_sdate = request.get("searSdate", "")
    sear_edate = request.get("searEdate", "")
    sear_emp_code = request.get("searEmpCode", "")

    try:
        conn = mysql_connector.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            ssl_disabled=True
        )
        cursor = conn.cursor(DictCursor)

        # WHERE 조건 구성
        where_clause = "WHERE 1=1"
        params = []

        if sear_emp_code:
            where_clause += " AND A.PRS_NUM = %s"
            params.append(sear_emp_code)

        if sear_keyword:
            where_clause += f" AND A.{sear_key} LIKE %s"
            params.append(f"%{sear_keyword}%")

        if sear_sdate and sear_edate:
            where_clause += " AND DATE(A.MK_DT) BETWEEN %s AND %s"
            params.append(sear_sdate)
            params.append(sear_edate)

        # 문서 목록 조회
        base_query = """
            SELECT
                A.APPV_DOC_CODE,
                A.TITLE,
                A.DOC_CLASS_CODE,
                D.DOC_CLASS_NM,
                DATE_FORMAT(A.MK_DT, '%%Y-%%m-%%d %%H:%%i') AS MK_DT2,
                A.PRS_NM,
                A.T_STAT,
                CASE A.T_STAT
                    WHEN '1' THEN '진행중'
                    WHEN '5' THEN '완결'
                    WHEN '8' THEN '취소'
                    ELSE '대기'
                END AS T_STAT_NM,
                IF(K.APPV_DOC_CODE IS NOT NULL, 'Y', 'N') AS KEEP
            FROM
                appv_doc A
                LEFT JOIN doc_class_code D ON A.DOC_CLASS_CODE = D.DOC_CLASS_CODE
                LEFT JOIN appv_doc_keep K ON A.APPV_DOC_CODE = K.APPV_DOC_CODE
        """
        query = base_query + where_clause + " ORDER BY A.MK_DT DESC LIMIT 1000"

        if params:
            cursor.execute(query, tuple(params))
        else:
            cursor.execute(query)
        result = cursor.fetchall()

        cursor.close()
        conn.close()

        return JSONResponse(
            content={
                "status": "success",
                "message": f"{len(result)}건의 문서를 조회했습니다.",
                "data": result
            }
        )

    except mysql_connector.Error as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"Database error: {str(e)}"
            }
        )

@app.get("/api/document/{doc_code}")
async def get_document(doc_code: str):
    """문서 상세 조회 - MySQL"""
    try:
        conn = mysql_connector.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            ssl_disabled=True
        )
        cursor = conn.cursor(DictCursor)

        query = """
            SELECT
                A.APPV_DOC_CODE, A.TITLE, A.CONTENTS, A.DOC_CLASS_CODE,
                A.FILE1_BRIF, A.FILE2_BRIF,
                A.ETC1, A.ETC2, A.ETC3, A.ETC4,
                A.PRS_NUM, A.PRS_NM,
                DATE_FORMAT(A.MK_DT, '%%Y-%%m-%%d %%H:%%i') AS MK_DT2
            FROM appv_doc A
            WHERE A.APPV_DOC_CODE = %s
        """

        cursor.execute(query, (doc_code,))
        result = cursor.fetchone()

        cursor.close()
        conn.close()

        if not result:
            return JSONResponse(
                status_code=404,
                content={"status": "error", "message": "문서를 찾을 수 없습니다."}
            )

        return JSONResponse(
            content={
                "status": "success",
                "data": result
            }
        )

    except mysql_connector.Error as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"Database error: {str(e)}"}
        )

@app.post("/api/document")
async def save_document(request: Request):
    """문서 저장 (신규/수정) - MySQL"""
    try:
        # FormData 파싱
        form = await request.form()
        doc_code = form.get('docCode', '')
        doc_class = form.get('docClass')
        title = form.get('title')
        contents = form.get('contents', '')
        etc1 = form.get('etc1', '')
        etc2 = form.get('etc2', '')
        etc3 = form.get('etc3', '')
        file1_desc = form.get('file1Desc', '')
        file2_desc = form.get('file2Desc', '')

        conn = mysql_connector.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            ssl_disabled=True
        )
        cursor = conn.cursor()

        if doc_code:
            # 수정
            query = """
                UPDATE appv_doc SET
                    TITLE = %s,
                    CONTENTS = %s,
                    DOC_CLASS_CODE = %s,
                    FILE1_BRIF = %s,
                    FILE2_BRIF = %s,
                    ETC1 = %s,
                    ETC2 = %s,
                    ETC3 = %s
                WHERE APPV_DOC_CODE = %s
            """
            cursor.execute(query, (
                title, contents, doc_class,
                file1_desc, file2_desc,
                etc1, etc2, etc3,
                doc_code
            ))
            message = "문서가 수정되었습니다."
        else:
            # 신규
            query = """
                INSERT INTO appv_doc (
                    TITLE, CONTENTS, DOC_CLASS_CODE,
                    FILE1_BRIF, FILE2_BRIF,
                    ETC1, ETC2, ETC3,
                    MK_DT, PRS_NUM, PRS_NM, T_STAT
                ) VALUES (
                    %s, %s, %s,
                    %s, %s,
                    %s, %s, %s,
                    NOW(), '00001', 'ADMIN', '1'
                )
            """
            cursor.execute(query, (
                title, contents, doc_class,
                file1_desc, file2_desc,
                etc1, etc2, etc3
            ))
            message = "문서가 등록되었습니다."

        conn.commit()
        cursor.close()
        conn.close()

        return JSONResponse(
            content={
                "status": "success",
                "message": message
            }
        )

    except mysql_connector.Error as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"Database error: {str(e)}"}
        )

@app.delete("/api/document/{doc_code}")
async def delete_document(doc_code: str):
    """문서 삭제 - MySQL"""
    try:
        conn = mysql_connector.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            ssl_disabled=True
        )
        cursor = conn.cursor()

        query = "DELETE FROM appv_doc WHERE APPV_DOC_CODE = %s"
        cursor.execute(query, (doc_code,))

        conn.commit()
        cursor.close()
        conn.close()

        return JSONResponse(
            content={
                "status": "success",
                "message": "문서가 삭제되었습니다."
            }
        )

    except mysql_connector.Error as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"Database error: {str(e)}"}
        )

@app.post("/api/document-keep")
async def toggle_document_keep(request: dict):
    """문서 보관 토글 - MySQL"""
    doc_code = request.get("docCode")
    action = request.get("action")  # INSERT or DELETE

    try:
        conn = mysql_connector.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            ssl_disabled=True
        )
        cursor = conn.cursor()

        if action == "DELETE":
            query = "DELETE FROM appv_doc_keep WHERE APPV_DOC_CODE = %s"
            cursor.execute(query, (doc_code,))
        else:
            query = """
                INSERT INTO appv_doc_keep (APPV_DOC_CODE, PRS_NUM, IDATE)
                VALUES (%s, '00001', NOW())
            """
            cursor.execute(query, (doc_code,))

        conn.commit()
        cursor.close()
        conn.close()

        return JSONResponse(
            content={
                "status": "success",
                "message": "보관 처리되었습니다."
            }
        )

    except mysql_connector.Error as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"Database error: {str(e)}"}
        )

@app.get("/get-settings")
async def get_settings():
    """현재 환경변수 설정 조회 (비밀번호는 마스킹) - .env 파일에서 실시간으로 읽음"""
    try:
        # .env 파일에서 실시간으로 읽기
        env_file_path = ".env"
        current_env_vars = {}

        if os.path.exists(env_file_path):
            with open(env_file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        current_env_vars[key.strip()] = value.strip()

        # 비밀번호 마스킹 처리
        dev_pwd_set = current_env_vars.get("DEV_ORACLE_PASSWORD") and len(current_env_vars.get("DEV_ORACLE_PASSWORD", "")) > 0
        prod_pwd_set = current_env_vars.get("PROD_ORACLE_PASSWORD") and len(current_env_vars.get("PROD_ORACLE_PASSWORD", "")) > 0
        api_key_set = current_env_vars.get("ANTHROPIC_API_KEY") and len(current_env_vars.get("ANTHROPIC_API_KEY", "")) > 5

        settings = {
            "db_environment": current_env_vars.get("DB_ENVIRONMENT", "DEV"),
            "dev_oracle_user": current_env_vars.get("DEV_ORACLE_USER", ""),
            "dev_oracle_password": "********" if dev_pwd_set else "",
            "dev_oracle_dsn": current_env_vars.get("DEV_ORACLE_DSN", ""),
            "prod_oracle_user": current_env_vars.get("PROD_ORACLE_USER", ""),
            "prod_oracle_password": "********" if prod_pwd_set else "",
            "prod_oracle_dsn": current_env_vars.get("PROD_ORACLE_DSN", ""),
            "anthropic_api_key": "********" if api_key_set else "",
            "google_chat_webhook": current_env_vars.get("GOOGLE_CHAT_WEBHOOK_URL", "")
        }

        return JSONResponse(
            content={
                "status": "success",
                "message": "설정을 불러왔습니다.",
                "data": settings
            }
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"설정 조회 실패: {str(e)}"
            }
        )

@app.post("/save-settings")
async def save_settings(request: dict):
    """환경변수 설정 저장 (.env 파일에 기록)"""
    try:
        env_file_path = ".env"

        # 기존 .env 파일 읽기
        env_vars = {}
        old_db_env = None
        if os.path.exists(env_file_path):
            with open(env_file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        env_vars[key.strip()] = value.strip()
                        if key.strip() == 'DB_ENVIRONMENT':
                            old_db_env = value.strip()

        # 새로운 설정으로 업데이트 (키가 존재하면 업데이트)
        keys_to_update = [
            'DB_ENVIRONMENT',
            'DEV_ORACLE_USER', 'DEV_ORACLE_PASSWORD', 'DEV_ORACLE_DSN',
            'PROD_ORACLE_USER', 'PROD_ORACLE_PASSWORD', 'PROD_ORACLE_DSN',
            'ANTHROPIC_API_KEY', 'GOOGLE_CHAT_WEBHOOK_URL'
        ]

        new_db_env = None
        updated_keys = []

        for key in keys_to_update:
            # Pydantic 모델의 필드명 (snake_case)을 환경 변수명(UPPER_CASE)으로 변환
            request_key = key.lower()
            if request_key in request and request[request_key]:
                # 비밀번호 필드는 비어있지 않은 경우에만 업데이트
                if 'password' in request_key and request[request_key] == '********':
                    continue
                if 'api_key' in request_key and request[request_key] == '********':
                    continue

                env_vars[key] = request[request_key]
                updated_keys.append(key)

                # DB_ENVIRONMENT 변경 추적
                if key == 'DB_ENVIRONMENT':
                    new_db_env = request[request_key]

        # .env 파일에 쓰기
        with open(env_file_path, 'w', encoding='utf-8') as f:
            for key, value in env_vars.items():
                f.write(f"{key}={value}\n")

        # 로그 출력 (환경 변경 시)
        message = "설정이 저장되었습니다."
        if new_db_env and old_db_env != new_db_env:
            env_name = "개발 서버 (Docker)" if new_db_env == "DEV" else "실서버"
            print(f"✅ DB 환경 변경: {old_db_env} -> {new_db_env} ({env_name})")
            message = f"설정이 저장되었습니다. DB 환경이 {env_name}로 변경되었습니다. 서버를 재시작해주세요."

        return JSONResponse(
            content={
                "status": "success",
                "message": message,
                "updated_keys": updated_keys,
                "db_environment": new_db_env or old_db_env or "DEV"
            }
        )

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"❌ 설정 저장 오류:\n{error_detail}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"설정 저장 실패: {str(e)}"
            }
        )

@app.get("/api/ip-info")
async def get_ip_info():
    """현재 서버의 IP 정보 조회"""
    import socket
    try:
        import requests
    except ImportError:
        # requests 모듈이 없는 경우 대체 방법 사용
        requests = None

    try:
        # 로컬 IP 확인
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)

        # 공인 IP 확인
        public_ip = None
        if requests:
            try:
                public_ip = requests.get('http://ifconfig.me', timeout=5).text.strip()
            except Exception as e:
                public_ip = "확인 불가 (요청 실패)"
        else:
            public_ip = "확인 불가 (requests 모듈 없음)"

        # 환경 변수에서 환경 구분
        is_docker = os.path.exists('/.dockerenv') or os.getenv('DOCKER_HOSTNAME')

        return JSONResponse(
            content={
                "status": "success",
                "data": {
                    "hostname": hostname,
                    "local_ip": local_ip,
                    "public_ip": public_ip,
                    "is_docker": is_docker,
                    "db_environment": os.getenv("DB_ENVIRONMENT", "DEV"),
                    "oracle_dsn": ORACLE_DSN,
                    "mysql_host": MYSQL_HOST
                }
            }
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"IP 정보 조회 실패: {str(e)}"
            }
        )

# To run: uvicorn main:app --reload
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8001)

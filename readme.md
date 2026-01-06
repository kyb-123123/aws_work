# WORKLOG System

AI 기반 업무일지 관리 시스템 - FastAPI + Oracle + MySQL

## 프로젝트 개요

업무 내용을 AI로 분석하여 자동으로 시간대별 업무일지를 생성하고, 주간 보고서를 작성할 수 있는 웹 애플리케이션입니다.

## 기술 스택

- **Backend**: FastAPI, Python 3.14+
- **Database**: Oracle 10g/11g, MySQL 8.0
- **AI**: Anthropic Claude API
- **Frontend**: Vanilla JavaScript, HTML, CSS

## 환경 요구사항

### 필수 설치 항목

1. **Python 3.14+**
2. **Oracle Instant Client** (Oracle 11g 지원을 위한 Thick mode 필요)
   - 경로: `C:\instanceClient_11_2`
3. **Visual C++ Redistributable** (Oracle Client 종속성)
   - [다운로드 링크](https://www.microsoft.com/en-us/download/details.aspx?id=26999)
4. **Node.js** (npm 사용 시)

## 설치 및 설정

### 1. Python 패키지 설치

```bash
python -m pip install -r requirements.txt
```

또는

```bash
npm run install-deps
```

### 2. Oracle Instant Client 설정

Oracle 11g 데이터베이스 연결을 위해 Thick mode가 필요합니다.

1. Oracle Instant Client를 `C:\instanceClient_11_2`에 설치
2. Visual C++ Redistributable 설치
3. `main.py`에서 자동으로 thick mode 초기화됨

```python
# main.py에서 자동 설정됨
oracledb.init_oracle_client(lib_dir=r"C:\instanceClient_11_2")
```

### 3. 환경 변수 설정

`.env` 파일 생성 (`.env.example` 참고):

```env
# Database Environment (DEV or PROD)
DB_ENVIRONMENT=PROD

# DEV Oracle Database
DEV_ORACLE_USER=your_user
DEV_ORACLE_PASSWORD=your_password
DEV_ORACLE_DSN=host:port/service_name

# PROD Oracle Database
PROD_ORACLE_USER=your_user
PROD_ORACLE_PASSWORD=your_password
PROD_ORACLE_DSN=host:port/service_name

# Anthropic API
ANTHROPIC_API_KEY=your_api_key

# MySQL Database
MYSQL_USER=your_user
MYSQL_PASSWORD=your_password
MYSQL_HOST=localhost
MYSQL_DATABASE=your_database

# Google Chat Webhook (선택사항)
GOOGLE_CHAT_WEBHOOK_URL=your_webhook_url
```

## 실행 방법

### 방법 1: Python 직접 실행 (권장)

```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### 방법 2: npm 사용

```bash
npm run dev
```

**참고**: npm 실행 시 가끔 segmentation fault가 발생할 수 있습니다. Python 직접 실행이 더 안정적입니다.

## 서버 접속

```
http://localhost:8000
```

## 주요 기능

### 1. 업무일지 자동 생성
- AI가 업무 내용을 분석하여 시간대별(08시~17시, 12시 제외)로 자동 분배
- 프로젝트 코드별 업무 시간 추적

### 2. 업무 분석
- 사원번호로 업무 등록 데이터 조회
- 샘플 쿼리 생성 및 실행

### 3. 주간 보고서
- 주간 업무 내용 엑셀 다운로드
- Google Chat 자동 전송 기능
- 매주 금요일 오전 9시 자동 제출 옵션

### 4. 문서 관리
- 문서 목록 조회 및 검색
- 파일 업로드 및 다운로드

## API 엔드포인트

- `GET /` - 메인 페이지
- `GET /dashboard` - 업무일지 대시보드
- `POST /worklog` - 업무일지 생성
- `GET /dbtest` - 데이터베이스 연결 테스트
- `POST /get-worklog` - 업무일지 조회
- `POST /get-monthly-worklog` - 월간 업무일지 조회
- `POST /get-weekly-report` - 주간 보고서 조회
- `POST /download-weekly-excel` - 주간 엑셀 다운로드

## 문제 해결

### Oracle 연결 오류 (DPY-3010: thin mode 오류)

Oracle 11g는 thin mode를 지원하지 않으므로 thick mode가 필요합니다.

**해결책:**
1. Oracle Instant Client 설치 확인
2. Visual C++ Redistributable 설치 확인
3. `main.py`의 경로가 올바른지 확인
4. 서버 재시작

### Port 8000 이미 사용 중

```bash
# Windows
netstat -ano | findstr :8000
taskkill /F /PID [프로세스ID]

# 또는 모든 Python 프로세스 종료
powershell -Command "Get-Process -Name python | Stop-Process -Force"
```

## Docker/Podman 사용 안 함

이 프로젝트는 **Docker/Podman 없이** 로컬 Python 환경에서 실행됩니다.
Oracle Client Thick mode와 Docker/Podman 간의 충돌을 피하기 위해 직접 실행 방식을 사용합니다.

## 개발 참고사항

### 코드 수정 시

서버는 자동 reload 없이 실행됩니다. 코드 수정 후 서버를 재시작해야 합니다.

```bash
# Ctrl+C로 서버 종료 후
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### Database 환경 전환

`.env` 파일의 `DB_ENVIRONMENT` 값을 변경:
- `DEV`: 개발 환경
- `PROD`: 운영 환경

## 라이선스

© 2024 WORKLOG System. All rights reserved.

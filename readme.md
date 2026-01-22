# WORKLOG System

AI 기반 업무일지 관리 시스템 - FastAPI + Oracle + MySQL

## 프로젝트 개요

업무 내용을 AI로 분석하여 자동으로 시간대별 업무일지를 생성하고, 주간 보고서를 작성할 수 있는 웹 애플리케이션입니다.

## 기술 스택

- **Backend**: FastAPI, Python 3.10
- **Database**: Oracle 10g/11g, MySQL 8.0
- **AI**: Anthropic Claude API
- **Frontend**: Vanilla JavaScript, HTML, CSS
- **Container**: Docker / Podman

## 환경 요구사항

### 필수 설치 항목

1. **Podman** 또는 **Docker Desktop**
   - Podman 설치: https://podman.io/getting-started/installation
   - Docker Desktop: https://www.docker.com/products/docker-desktop

2. **Git** (소스 코드 클론용)

### 선택 설치 항목

- **Node.js** (로컬 개발 시 npm 스크립트 사용)

## 설치 및 설정

### 1. 소스 코드 클론

```bash
git clone <repository-url>
cd aws-work
```

### 2. 환경 변수 설정

`.env` 파일 생성 (`.env.example` 참고):

```env
# Database Environment (DEV or PROD)
DB_ENVIRONMENT=PROD

# DEV Oracle Database
DEV_ORACLE_USER=your_dev_user
DEV_ORACLE_PASSWORD=your_dev_password
DEV_ORACLE_DSN=host:port/service_name

# PROD Oracle Database
PROD_ORACLE_USER=your_prod_user
PROD_ORACLE_PASSWORD=your_prod_password
PROD_ORACLE_DSN=host:port/service_name

# Anthropic API
ANTHROPIC_API_KEY=your_api_key

# MySQL Database
MYSQL_USER=your_mysql_user
MYSQL_PASSWORD=your_mysql_password
MYSQL_HOST=localhost
MYSQL_DATABASE=your_database

# Google Chat Webhook (선택사항)
GOOGLE_CHAT_WEBHOOK_URL=your_webhook_url

# TinyMCE API Key (선택사항)
TINYMCE_API_KEY=your_tinymce_api_key
```

### 3. Docker 이미지 빌드

```bash
# Podman 사용
podman compose build

# 또는 Docker 사용
docker compose build
```

### 4. 컨테이너 시작

```bash
# Podman 사용
podman compose up -d

# 또는 Docker 사용
docker compose up -d
```

## 실행 방법

### 컨테이너 시작

```bash
# 백그라운드 실행
podman compose up -d

# 로그 확인
podman logs -f python-oracle-app
```

### 컨테이너 재시작

```bash
podman compose restart
```

### 컨테이너 정지

```bash
podman compose down
```

### 컨테이너 재생성 (코드 변경 시)

```bash
podman compose up -d --force-recreate
```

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

### 페이지 라우팅
| 엔드포인트 | 설명 |
|-----------|------|
| `GET /` | 메인 페이지 |
| `GET /dashboard` | 업무일지 대시보드 |
| `GET /worklog` | 업무 데이터 분석 |
| `GET /calendar` | 업무캘린더 |
| `GET /weekly-report` | 주간 업무보고 |
| `GET /settings` | 설정 |

### 데이터 API
| 엔드포인트 | 설명 |
|-----------|------|
| `POST /worklog` | 업무일지 생성 |
| `POST /simulate-worklog` | 업무일지 시뮬레이션 |
| `POST /get-worklog` | 업무일지 조회 |
| `POST /get-monthly-worklog` | 월간 업무일지 |
| `POST /get-weekly-report` | 주간 보고서 조회 |
| `POST /download-weekly-excel` | 주간 엑셀 다운로드 |
| `POST /generate-weekly-report` | AI 주간 보고서 생성 |
| `GET /analyze-employee/{employee_id}` | 사원별 업무 분석 |
| `GET /dbtest` | 데이터베이스 연결 테스트 |

### 문서 관리 API
| 엔드포인트 | 설명 |
|-----------|------|
| `GET /api/payment-documents` | 결제 문서 목록 |
| `POST /api/document` | 문서 저장 |
| `GET /api/document/{doc_code}` | 문서 조회 |
| `DELETE /api/document/{doc_code}` | 문서 삭제 |

## 문제 해결

### Oracle 연결 오류

컨테이너 내부에서 Oracle Instant Client가 정상적으로 로드되지 않는 경우:

```bash
# 컨테이너 로그 확인
podman logs python-oracle-app

# 컨테이너 재시작
podman compose restart

# 컨테이너 재빌드
podman compose up -d --force-recreate
```

### Port 8000 이미 사용 중

```bash
# Windows (Port 8000 사용 프로세스 확인)
netstat -ano | findstr :8000

# PID로 프로세스 종료
taskkill /F /PID [프로세스ID]

# 또는 컨테이너 정지 후 재시작
podman compose down
podman compose up -d
```

### .env 파일 변경이 반영되지 않음

서버는 시작 시점에 `.env` 파일을 읽습니다. 환경 변수를 변경한 후:

```bash
# 컨테이너 재시작
podman compose restart

# 또는 완전 재생성
podman compose down
podman compose up -d
```

### 컨테이너에 .env 파일이 마운트되지 않음

`.dockerignore` 파일에 `.env`가 포함되어 있는지 확인하세요. `.dockerignore`에서 `.env` 라인을 주석 처리하거나 제거해야 합니다:

```dockerignore
# .dockerignore

__pycache__
*.pyc
*.pyo
*.pyd
.Python
env/
venv/
.venv
*.egg-info/
dist/
build/
.git
.gitignore
README.md
# .env  # 이 라인을 주석 처리
*.log
```

## Docker/Podman 환경 특이사항

### Oracle Instant Client

Docker 이미지 빌드 시 Oracle Instant Client가 자동으로 설치됩니다. 로컬에 별도로 설치할 필요가 없습니다.

### 네트워크 모드

`docker-compose.yml`에서 `network_mode: host`를 사용하여 호스트 네트워크에 직접 연결됩니다. 이로 인해 `localhost:8000`으로 접속할 수 있습니다.

### 볼륨 마운트

현재 디렉토리가 `/app`에 마운트되므로, 코드 수정 시 즉시 반영됩니다. 하지만 파이썬 패키지(`requirements.txt`) 변경 시 이미지를 재빌드해야 합니다.

### 환경 변수

`.env` 파일이 컨테이너에 마운트되어 서버 실행 시 로드됩니다.

## 개발 참고사항

### 코드 수정 시

FastAPI는 기본적으로 자동 reload를 지원하지 않습니다 (`--reload` 옵션은 테스트용). 코드 수정 후:

```bash
# 컨테이너 재시작
podman compose restart
```

### 파이썬 패키지 추가 시

`requirements.txt`에 패키지를 추가한 후 이미지를 재빌드하세요:

```bash
podman compose build
podman compose up -d
```

### Database 환경 전환

`.env` 파일의 `DB_ENVIRONMENT` 값을 변경한 후 컨테이너를 재시작하세요:

```env
DB_ENVIRONMENT=DEV   # 개발 환경
DB_ENVIRONMENT=PROD  # 운영 환경
```

### 로그 확인

```bash
# 실시간 로그 확인
podman logs -f python-oracle-app

# 최근 50줄 로그 확인
podman logs --tail 50 python-oracle-app
```

### 컨테이너 내부 접속

```bash
# bash 쉘로 접속
podman exec -it python-oracle-app bash

# or
podman exec -it python-oracle-app sh
```

## 구조

```
aws-work/
├── main.py                   # FastAPI 메인 애플리케이션
├── requirements.txt          # Python 의존성
├── Dockerfile               # Docker 이미지 빌드 설정
├── docker-compose.yml       # 컨테이너 구성
├── .env                    # 환경 변수 (git에 커밋되지 않음)
├── .env.example            # 환경 변수 예시
├── .dockerignore           # Docker 무시 파일 목록
├── static/                # 프론트엔드 파일 (HTML/CSS/JS)
└── scripts_archive/       # 분석/테스트 스크립트들
```

## 라이선스

© 2024 WORKLOG System. All rights reserved.

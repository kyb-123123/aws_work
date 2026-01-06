# Scripts Archive

이 디렉토리에는 개발 및 테스트 과정에서 사용한 스크립트 파일들이 보관되어 있습니다.

## 테스트 파일

- `test_oracle_connection.py` - Oracle 데이터베이스 연결 테스트
- `test_models.py` - 모델 테스트
- `test_excel_download.py` - 엑셀 다운로드 기능 테스트

## 체크 파일

- `check_oracle_tables.php` - Oracle 테이블 확인 (PHP)
- `check_appv_table.py` - APPV 테이블 확인
- `check_mysql_tables.py` - MySQL 테이블 확인
- `check_real_format.py` - 실제 서버 포맷 확인

## 분석/유틸리티 파일

- `analyze_real_server.py` - 실제 서버 분석
- `compare_with_real.py` - 실제 서버와 비교
- `schema_analyzer.py` - 스키마 분석
- `run_query.py` - 쿼리 실행 유틸리티
- `migrate_env.py` - 환경 변수 마이그레이션

## 사용법

필요시 이 디렉토리의 스크립트들을 프로젝트 루트로 복사하여 사용할 수 있습니다.

```bash
# 예시: 테스트 파일 실행
python scripts_archive/test_oracle_connection.py
```

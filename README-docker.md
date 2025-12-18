# Oracle XE 11g + Python 3.10 Docker Environment

## 구성 요소

- **Oracle XE 11g**: Oracle Database Express Edition 11g
- **Python 3.10**: cx_Oracle 포함 Python 환경

## 사용 방법

### 1. Docker 컨테이너 시작

```bash
docker-compose up -d
```

### 2. Oracle DB 준비 대기 (약 1-2분 소요)

Oracle이 완전히 시작될 때까지 기다립니다.

```bash
docker-compose logs -f oracle
```

"DATABASE IS READY TO USE!" 메시지가 나타나면 준비 완료

### 3. Python 컨테이너 접속

```bash
docker-compose exec python-app bash
```

### 4. Oracle 연결 테스트

```bash
python test_oracle_connection.py
```

### 5. Python 코드 실행

컨테이너 내부에서:

```bash
python your_script.py
```

## 접속 정보

- **Oracle Host**: oracle (컨테이너 내부) / localhost (호스트)
- **Port**: 1521
- **SID**: XE
- **Username**: system
- **Password**: oracle
- **Web Management**: http://localhost:5500/apex

## Python에서 Oracle 연결 예제

```python
import cx_Oracle

# 연결 생성
dsn = cx_Oracle.makedsn('oracle', '1521', sid='XE')
connection = cx_Oracle.connect(user='system', password='oracle', dsn=dsn)

# 쿼리 실행
cursor = connection.cursor()
cursor.execute("SELECT * FROM dual")
print(cursor.fetchone())

# 연결 종료
cursor.close()
connection.close()
```

## 컨테이너 관리

### 중지
```bash
docker-compose down
```

### 데이터 포함 완전 삭제
```bash
docker-compose down -v
```

### 로그 확인
```bash
docker-compose logs oracle
docker-compose logs python-app
```

## 주의사항

- Oracle XE 11g는 초기 시작에 1-2분 정도 소요됩니다
- 기본 비밀번호(oracle)는 보안을 위해 변경하는 것을 권장합니다
- 데이터는 Docker 볼륨에 저장되므로 컨테이너 재시작 시에도 유지됩니다

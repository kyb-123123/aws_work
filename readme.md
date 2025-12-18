
docker-compose down && docker-compose up -d 


  Test-Path "C:\ProgramData\MySQL\MySQL Server 8.0\Data"

  결과가 False이면 데이터 디렉토리를 다시 초기화해야 합니다:

  .\mysqld.exe --defaults-file="C:\ProgramData\MySQL\MySQL Server 8.0\my.ini" --initialize-insecure --console
 

 

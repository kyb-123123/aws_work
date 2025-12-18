<?php
// Oracle Instant Client 경로 설정
putenv("PATH=".getenv("PATH").";C:\\instantclient_11_2");

echo "=== PHP 환경 확인 ===\n";
echo "PHP Version: " . phpversion() . "\n";
echo "Oracle Instant Client: C:\\instantclient_11_2\n\n";

// OCI8 확장 확인
if (!extension_loaded('oci8')) {
    echo "⚠ OCI8 확장이 로드되지 않았습니다.\n";
    echo "시도: OCI8 확장 동적 로드...\n";

    // php_oci8_11g.dll 시도
    if (@dl('php_oci8_11g.dll')) {
        echo "✓ php_oci8_11g.dll 로드 성공!\n\n";
    } elseif (@dl('php_oci8.dll')) {
        echo "✓ php_oci8.dll 로드 성공!\n\n";
    } else {
        echo "✗ OCI8 확장 로드 실패\n";
        echo "\n해결 방법:\n";
        echo "1. C:\\php\\php.ini 파일을 열고\n";
        echo "2. ;extension=oci8_11g 또는 ;extension=oci8_12c 라인을 찾아서\n";
        echo "3. 앞의 세미콜론(;)을 제거하여 활성화\n";
        echo "4. 시스템 환경변수 PATH에 C:\\instantclient_11_2 추가\n";
        echo "5. 웹서버 재시작\n\n";
        die("OCI8 확장을 수동으로 활성화해주세요.\n");
    }
} else {
    echo "✓ OCI8 확장이 이미 로드되어 있습니다.\n\n";
}

// Oracle DB 연결 정보
$host = "54.180.190.149";
$port = "1521";
$service_name = "ORCL";
$userid = "PBKADMIN";
$password = "ALSUDHKTJRFB";
$charset = 'AL32UTF8';

echo "=== Oracle DB 연결 시도 ===\n";
echo "Host: $host\n";
echo "Port: $port\n";
echo "Service: $service_name\n";
echo "User: $userid\n\n";

// TNS 문자열 생성
$tns = "(DESCRIPTION=
    (CONNECT_TIMEOUT=5)
    (ADDRESS=(PROTOCOL=TCP)(HOST={$host})(PORT={$port}))
    (CONNECT_DATA=(SERVICE_NAME={$service_name}))
)";

$conn = @oci_connect($userid, $password, $tns, $charset);

if (!$conn) {
    $e = oci_error();
    die("Oracle 연결 실패: " . $e['message'] . "\n");
}

echo "✓ Oracle DB 연결 성공!\n\n";

// 1. PROJECT_WORK_TIME_H 테이블 구조 확인
echo "=== 1. PROJECT_WORK_TIME_H 테이블 구조 ===\n";
$sql1 = "SELECT COLUMN_NAME, DATA_TYPE, DATA_LENGTH, NULLABLE
         FROM USER_TAB_COLUMNS
         WHERE TABLE_NAME = 'PROJECT_WORK_TIME_H'
         ORDER BY COLUMN_ID";
$stmt1 = oci_parse($conn, $sql1);
oci_execute($stmt1);

while ($row = oci_fetch_assoc($stmt1)) {
    echo sprintf("%-20s %-15s %-10s %s\n",
        $row['COLUMN_NAME'],
        $row['DATA_TYPE'],
        "(".$row['DATA_LENGTH'].")",
        $row['NULLABLE'] == 'Y' ? 'NULL' : 'NOT NULL'
    );
}

// 2. PROJECT_WORK_TIME_D 테이블 구조 확인
echo "\n=== 2. PROJECT_WORK_TIME_D 테이블 구조 ===\n";
$sql2 = "SELECT COLUMN_NAME, DATA_TYPE, DATA_LENGTH, NULLABLE
         FROM USER_TAB_COLUMNS
         WHERE TABLE_NAME = 'PROJECT_WORK_TIME_D'
         ORDER BY COLUMN_ID";
$stmt2 = oci_parse($conn, $sql2);
oci_execute($stmt2);

while ($row = oci_fetch_assoc($stmt2)) {
    echo sprintf("%-20s %-15s %-10s %s\n",
        $row['COLUMN_NAME'],
        $row['DATA_TYPE'],
        "(".$row['DATA_LENGTH'].")",
        $row['NULLABLE'] == 'Y' ? 'NULL' : 'NOT NULL'
    );
}

// 3. 샘플 데이터 조회 (info.txt 기준)
echo "\n=== 3. PROJECT_WORK_TIME_H 샘플 데이터 (강영보, 20251202) ===\n";
$sql3 = "SELECT * FROM PROJECT_WORK_TIME_H
         WHERE PJWT_DATE='20251202' AND PJWT_STCODE='100899'
         AND ROWNUM <= 3";
$stmt3 = oci_parse($conn, $sql3);
oci_execute($stmt3);

while ($row = oci_fetch_assoc($stmt3)) {
    print_r($row);
}

// 4. 상세 데이터 조회
echo "\n=== 4. PROJECT_WORK_TIME_D 샘플 데이터 (강영보, 20251202) ===\n";
$sql4 = "SELECT * FROM PROJECT_WORK_TIME_D
         WHERE PJWT_DATE='20251202' AND PJWT_STCODE='100899'
         ORDER BY PJWT_TIME";
$stmt4 = oci_parse($conn, $sql4);
oci_execute($stmt4);

$cnt = 0;
while ($row = oci_fetch_assoc($stmt4)) {
    print_r($row);
    if (++$cnt >= 10) break;
}

// 5. 데이터 개수 확인
echo "\n=== 5. 데이터 개수 확인 ===\n";
$sql5 = "SELECT COUNT(*) as CNT FROM PROJECT_WORK_TIME_H
         WHERE PJWT_DATE='20251202' AND PJWT_STCODE='100899'";
$stmt5 = oci_parse($conn, $sql5);
oci_execute($stmt5);
$row5 = oci_fetch_assoc($stmt5);
echo "PROJECT_WORK_TIME_H: " . $row5['CNT'] . " 건\n";

$sql6 = "SELECT COUNT(*) as CNT FROM PROJECT_WORK_TIME_D
         WHERE PJWT_DATE='20251202' AND PJWT_STCODE='100899'";
$stmt6 = oci_parse($conn, $sql6);
oci_execute($stmt6);
$row6 = oci_fetch_assoc($stmt6);
echo "PROJECT_WORK_TIME_D: " . $row6['CNT'] . " 건\n";

// 연결 종료
oci_close($conn);
echo "\n✓ 작업 완료!\n";
?>

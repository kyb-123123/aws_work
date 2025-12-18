
\
oracle10g 
 1. 프로젝트/업무 유형 분류 코드 조회 (BAS 테이블):

   1         select BAS_CODE,BAS_NAME
   2         from BAS
   3         where BAS_CODE like 'J4%' and BAS_STATE='1'
   4         order by $order BAS_ORD,BAS_NAME,BAS_CODE

       2. 특정 일자 및 직원에 대한 업무 시간 헤더 데이터 조회 (PROJECT_WORK_TIME_H 테이블):

   1         select
   2             PJW_CODE,PJWT_PLAN_MEMO,PJWT_ETC_MEMO
   3         from PROJECT_WORK_TIME_H
   4         where PJWT_DATE='".$PJWT_DATE."' and PJWT_STCODE='".$ST_CODE."'
       3. 특정 일자 및 직원에 대한 업무 시간 세부 데이터 조회 (PROJECT_WORK_TIME_D, PROJECT_WORK, FILES 테이블   
          조인):

    1         select
    2             A.PJW_CODE,A.PJWT_TIME,A.PJWT_CONTENT,A.PJWT_TYPE,A.FILECODE,A.IS_30MIN,A.ACTUAL_TIME
    3             ,B.PJW_TITLE
    4             ,C.OFNAME
    5         from
    6             PROJECT_WORK_TIME_D A
    7             inner join PROJECT_WORK B on A.PJW_CODE=B.PJW_CODE
    8             left join FILES C on A.FILECODE=C.FCODE
    9         where A.PJWT_DATE='".$PJWT_DATE."' and A.PJWT_STCODE='".$ST_CODE."'
   10         order by A.PJWT_TIME,A.PJW_CODE
       4. 연구 인력 제한 설정을 위한 PRS_MASTER 데이터 조회:

   1         select PRS_NUM
   2         from PRS_MASTER
   3         where FLAG='1'
   4             and (STA_CODE='2003' or part_code='4048')     
   5             and PRS_NUM not in ('20170913','20240406')    
       5. 로그인한 사용자의 위치 정보 조회 (PRS_MASTER 테이블):




   1         select LOCATION
   2         from PRS_MASTER
   3         where PRS_NUM='".$_SESSION['login_pnum']."'




  1. 업무일지 등록 및 수정 (INSERT / UPDATE)

  등록과 수정은 Oracle의 MERGE 쿼리를 사용하여 한 번에 처리됩니다. MERGE는 특정 조건에 따라 데이터가 존재하면    
  UPDATE를, 존재하지 않으면 INSERT를 수행합니다.

   * 헤더 정보 (계획, 참고사항) 등록/수정:
      PROJECT_WORK_TIME_H 테이블에 PJWT_DATE(일자), PJW_CODE(프로젝트 코드), PJWT_STCODE(직원 코드)를 기준으로   
  데이터가 있는지 확인하고, 없으면 새로 추가(INSERT), 있으면 내용을 갱신(UPDATE)합니다.

    1     MERGE INTO PROJECT_WORK_TIME_H
    2     USING DUAL
    3         ON (
    4             PJWT_DATE='...' 
    5             and PJW_CODE='...' 
    6             and PJWT_STCODE='...'
    7         )
    8     WHEN MATCHED THEN
    9         UPDATE SET 
   10             PJWT_PLAN_MEMO='...',
   11             PJWT_ETC_MEMO='...',
   12             ...
   13     WHEN NOT MATCHED THEN
   14         INSERT (PJWT_DATE,PJW_CODE,PJWT_STCODE,PJWT_PLAN_MEMO, ...)
   15         VALUES ('...','...','...','...', ...)

   * 시간대별 상세 업무 내용 등록/수정:
      PROJECT_WORK_TIME_D 테이블에 PJWT_DATE(일자), PJW_CODE(프로젝트 코드), PJWT_STCODE(직원 코드),
  PJWT_TIME(시간대)을 기준으로 데이터 유무를 확인하고, 없으면 새로 추가(INSERT), 있으면 내용을      
  갱신(UPDATE)합니다. 첨부파일도 이 단계에서 처리됩니다.

    1     MERGE INTO PROJECT_WORK_TIME_D
    2     USING DUAL
    3         ON (
    4             PJWT_DATE='...' 
    5             and PJW_CODE='...' 
    6             and PJWT_STCODE='...'
    7             and PJWT_TIME='...'
    8         )
    9     WHEN MATCHED THEN
   10         UPDATE SET 
   11             PJWT_CONTENT='...',
   12             PJWT_TYPE='...',
   13             ...
   14     WHEN NOT MATCHED THEN
   15         INSERT (PJWT_DATE,PJW_CODE,PJWT_STCODE,PJWT_TIME,PJWT_CONTENT, ...)
   16         VALUES ('...','...','...','...','...', ...)

  2. 업무일지 삭제 (DELETE)

  삭제는 사용자가 화면에서 해당 항목을 지우고 저장했을 때 발생합니다. 시스템은 폼으로 전송된 데이터 목록에 없는  
  기존 데이터들을 삭제하는 방식으로 처리합니다.

   * 시간대별 상세 업무 내용 삭제:
      폼으로 전송된 모든 프로젝트 코드 + 시간대 조합의 목록을 만듭니다. 그리고 PROJECT_WORK_TIME_D 테이블에서    
  해당 날짜와 직원의 데이터 중, 이 목록에 포함되지 않은 모든 항목을 삭제합니다.

   1     delete from PROJECT_WORK_TIME_D
   2     where PJWT_DATE='...' and PJWT_STCODE='...' 
   3       and PJW_CODE||PJWT_TIME not in ('PJWCODE1TIME1','PJWCODE2TIME2',...)

   * 헤더 정보 삭제:
      만약 특정 프로젝트에 대한 모든 시간대별 업무 내용이 삭제되었다면, PROJECT_WORK_TIME_H 테이블에서도 해당
  프로젝트의 헤더 정보를 삭제합니다.

   1     delete from PROJECT_WORK_TIME_H
   2     where PJWT_DATE='...' and PJWT_STCODE='...'
   3       and PJW_CODE not in ('PJWCODE1','PJWCODE2',...)

  이 모든 과정은 하나의 트랜잭션(Transaction)으로 묶여 있어, 중간에 오류가 발생하면 모든 변경사항이 원래대로     
  복원(rollback)됩니다.


  
mysql 
  SELECT *   FROM PRS_MASTER   WHERE PRS_NM = '강영보';



oracle10g 
43.202.23.76
pbkadmin / alsudhktjrfb
1521/orcl


mysql 
localhost 
master/ dhfkstl3344
3306  
/posbankintra2

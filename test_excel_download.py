import requests
import json

# Test data
data = {
    "empName": "강영보",
    "startDate": "2025-12-29",
    "endDate": "2025-12-31",
    "data": [
        {
            "date": "2025-12-29",
            "time": "08",
            "project_code": "003243",
            "content": "테스트 업무",
            "type": "J404",
            "actual_time": 1.0
        },
        {
            "date": "2025-12-30",
            "time": "09",
            "project_code": "003243",
            "content": "테스트 업무2",
            "type": "J404",
            "actual_time": 2.0
        }
    ]
}

# Test download-report-excel endpoint
try:
    response = requests.post(
        'http://localhost:8000/download-report-excel',
        json=data,
        timeout=10
    )

    print(f"Status Code: {response.status_code}")
    print(f"Headers: {dict(response.headers)}")

    if response.status_code == 200:
        # Save the file
        with open('test_report.xls', 'wb') as f:
            f.write(response.content)
        print(f"✅ Excel file downloaded successfully! Size: {len(response.content)} bytes")
    else:
        print(f"❌ Error: {response.text}")

except Exception as e:
    print(f"❌ Exception: {str(e)}")

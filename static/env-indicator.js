// 환경 표시 배지를 추가하는 공통 JavaScript
(async function() {
    try {
        const response = await fetch('/get-settings');
        const result = await response.json();

        if (result.status === 'success') {
            const dbEnv = result.data.db_environment || 'DEV';
            const navbarContainer = document.querySelector('.navbar-container');

            if (navbarContainer) {
                // 환경 배지 생성
                const envBadge = document.createElement('div');
                envBadge.style.cssText = `
                    margin-left: auto;
                    padding: 8px 16px;
                    border-radius: 20px;
                    font-weight: bold;
                    font-size: 0.85rem;
                    display: flex;
                    align-items: center;
                    gap: 5px;
                `;

                if (dbEnv === 'DEV') {
                    envBadge.style.backgroundColor = '#17a2b8';
                    envBadge.style.color = 'white';
                    envBadge.innerHTML = '🔧 개발 환경';
                } else {
                    envBadge.style.backgroundColor = '#ff6b6b';
                    envBadge.style.color = 'white';
                    envBadge.innerHTML = '🚀 운영 환경';
                }

                // DB 연결 정보도 확인
                const dbTestResponse = await fetch('/dbtest');
                const dbTestResult = await dbTestResponse.json();

                if (dbTestResult.status === 'success') {
                    const dbHost = dbTestResult.data.connection_info.host;
                    envBadge.title = `연결된 DB: ${dbHost}`;
                }

                navbarContainer.appendChild(envBadge);
            }
        }
    } catch (error) {
        console.error('환경 표시 오류:', error);
    }
})();

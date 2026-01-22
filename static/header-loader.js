function loadHeader() {
    fetch('/static/header.html')
        .then(response => response.text())
        .then(html => {
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');
            const navbar = doc.querySelector('nav');

            const placeholder = document.getElementById('header-placeholder');
            if (placeholder && navbar) {
                placeholder.appendChild(navbar);

                // 현재 페이지에 active 클래스 추가
                const currentPath = window.location.pathname;
                const links = document.querySelectorAll('.navbar-menu a');
                links.forEach(link => {
                    if (link.getAttribute('href') === currentPath) {
                        link.classList.add('active');
                    }
                });
            }
        })
        .catch(error => console.error('Failed to load header:', error));
}

document.addEventListener('DOMContentLoaded', loadHeader);

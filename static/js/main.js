/**
 * 专利管理系统前端脚本
 * 目标：不依赖外部 Bootstrap/Chart.js，保持页面基础交互可用。
 */

document.addEventListener('DOMContentLoaded', function() {
    setupAlertDismiss();
    setupFormValidation();
    setupTableSearch();
    setupAnimations();
    setupBackToTop();
    setupCollapseToggles();
    setupModals();
});

function setupAlertDismiss() {
    document.querySelectorAll('[data-bs-dismiss="alert"]').forEach(function(button) {
        button.addEventListener('click', function() {
            const alert = button.closest('.alert');
            closeAlert(alert);
        });
    });

    document.querySelectorAll('.alert:not(.alert-persistent)').forEach(function(alert) {
        window.setTimeout(function() {
            closeAlert(alert);
        }, 5000);
    });
}

function closeAlert(alert) {
    if (!alert || alert.dataset.closed === '1') {
        return;
    }

    alert.dataset.closed = '1';
    alert.classList.remove('show');
    alert.classList.add('fade');
    alert.style.opacity = '0';

    window.setTimeout(function() {
        alert.remove();
    }, 200);
}

function setupFormValidation() {
    const forms = document.querySelectorAll('.needs-validation');

    Array.from(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }

            form.classList.add('was-validated');
        });
    });

    const today = new Date().toISOString().split('T')[0];
    document.querySelectorAll('input[type="date"]').forEach(function(datePicker) {
        if (!datePicker.hasAttribute('max') && !datePicker.dataset.allowFuture) {
            datePicker.setAttribute('max', today);
        }
    });
}

function setupTableSearch() {
    const searchInput = document.getElementById('table-search');
    if (!searchInput) {
        return;
    }

    searchInput.addEventListener('keyup', function() {
        const searchTerm = searchInput.value.trim().toLowerCase();
        const rows = document.querySelectorAll('table tbody tr');

        rows.forEach(function(row) {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(searchTerm) ? '' : 'none';
        });
    });
}

function setupAnimations() {
    document.querySelectorAll('.card').forEach(function(card, index) {
        card.classList.add('fade-in');
        card.style.animationDelay = (index * 0.1) + 's';
    });

    document.querySelectorAll('table tbody tr').forEach(function(row, index) {
        row.classList.add('fade-in');
        row.style.animationDelay = (index * 0.05) + 's';
    });
}

function setupBackToTop() {
    const backToTopBtn = document.getElementById('back-to-top');
    if (!backToTopBtn) {
        return;
    }

    window.addEventListener('scroll', function() {
        if (window.scrollY > 300) {
            backToTopBtn.classList.add('show');
        } else {
            backToTopBtn.classList.remove('show');
        }
    });

    backToTopBtn.addEventListener('click', function(event) {
        event.preventDefault();
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
}

function setupCollapseToggles() {
    document.querySelectorAll('[data-bs-toggle="collapse"]').forEach(function(button) {
        const targetSelector = button.getAttribute('data-bs-target');
        if (!targetSelector) {
            return;
        }

        const target = document.querySelector(targetSelector);
        if (!target) {
            return;
        }

        button.addEventListener('click', function() {
            const isExpanded = target.classList.toggle('show');
            button.setAttribute('aria-expanded', String(isExpanded));
            button.classList.toggle('collapsed', !isExpanded);
        });
    });
}

function setupModals() {
    document.querySelectorAll('[data-bs-toggle="modal"]').forEach(function(trigger) {
        const selector = trigger.getAttribute('data-bs-target');
        const modal = selector ? document.querySelector(selector) : null;
        if (!modal) {
            return;
        }

        trigger.addEventListener('click', function() {
            openModal(modal);
        });
    });

    document.querySelectorAll('[data-bs-dismiss="modal"]').forEach(function(button) {
        button.addEventListener('click', function() {
            closeModal(button.closest('.modal'));
        });
    });

    document.querySelectorAll('.modal').forEach(function(modal) {
        modal.addEventListener('click', function(event) {
            if (event.target === modal) {
                closeModal(modal);
            }
        });
    });

    document.addEventListener('keydown', function(event) {
        if (event.key !== 'Escape') {
            return;
        }

        const currentModal = document.querySelector('.modal.show');
        if (currentModal) {
            closeModal(currentModal);
        }
    });
}

function openModal(modal) {
    if (!modal) {
        return;
    }

    modal.classList.add('show');
    document.body.classList.add('modal-open');
}

function closeModal(modal) {
    if (!modal) {
        return;
    }

    modal.classList.remove('show');
    if (!document.querySelector('.modal.show')) {
        document.body.classList.remove('modal-open');
    }
}

function renderDoughnutChart(canvas, options) {
    if (!canvas || !canvas.getContext) {
        return;
    }

    const labels = options.labels || [];
    const data = options.data || [];
    const colors = options.colors || [];
    const total = data.reduce(function(sum, value) {
        return sum + Number(value || 0);
    }, 0);

    const ratio = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const width = Math.max(rect.width || 420, 320);
    const height = Math.max(rect.height || 250, 250);

    canvas.width = width * ratio;
    canvas.height = height * ratio;
    canvas.style.width = width + 'px';
    canvas.style.height = height + 'px';

    const ctx = canvas.getContext('2d');
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, width, height);

    if (!total) {
        ctx.fillStyle = '#5f6b73';
        ctx.font = '16px "Microsoft YaHei", sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('暂无统计数据', width / 2, height / 2);
        return;
    }

    const centerX = width * 0.32;
    const centerY = height * 0.5;
    const radius = Math.min(width, height) * 0.26;
    const lineWidth = Math.max(24, radius * 0.36);
    let startAngle = -Math.PI / 2;

    data.forEach(function(value, index) {
        const numericValue = Number(value || 0);
        const angle = (numericValue / total) * Math.PI * 2;
        if (!angle) {
            return;
        }

        ctx.beginPath();
        ctx.strokeStyle = colors[index] || '#0f4c5c';
        ctx.lineWidth = lineWidth;
        ctx.lineCap = 'round';
        ctx.arc(centerX, centerY, radius, startAngle, startAngle + angle);
        ctx.stroke();
        startAngle += angle;
    });

    ctx.fillStyle = '#192024';
    ctx.font = '700 28px "Microsoft YaHei", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(String(total), centerX, centerY + 8);

    ctx.fillStyle = '#5f6b73';
    ctx.font = '13px "Microsoft YaHei", sans-serif';
    ctx.fillText('专利总量', centerX, centerY + 30);

    const legendX = width * 0.58;
    const legendTop = height * 0.25;
    labels.forEach(function(label, index) {
        const y = legendTop + index * 34;
        ctx.fillStyle = colors[index] || '#0f4c5c';
        drawRoundedRect(ctx, legendX, y - 10, 14, 14, 4);
        ctx.fill();

        ctx.fillStyle = '#192024';
        ctx.font = '14px "Microsoft YaHei", sans-serif';
        ctx.textAlign = 'left';
        ctx.fillText(label, legendX + 22, y + 2);

        const percent = total ? Math.round((Number(data[index] || 0) / total) * 100) : 0;
        ctx.fillStyle = '#5f6b73';
        ctx.fillText(String(data[index] || 0) + ' (' + percent + '%)', legendX + 92, y + 2);
    });
}

function drawRoundedRect(ctx, x, y, width, height, radius) {
    const r = Math.min(radius, width / 2, height / 2);
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + width - r, y);
    ctx.quadraticCurveTo(x + width, y, x + width, y + r);
    ctx.lineTo(x + width, y + height - r);
    ctx.quadraticCurveTo(x + width, y + height, x + width - r, y + height);
    ctx.lineTo(x + r, y + height);
    ctx.quadraticCurveTo(x, y + height, x, y + height - r);
    ctx.lineTo(x, y + r);
    ctx.quadraticCurveTo(x, y, x + r, y);
    ctx.closePath();
}

function confirmDelete(event, itemName) {
    if (!confirm(`确定要删除“${itemName}”吗？此操作不可撤销。`)) {
        event.preventDefault();
        return false;
    }
    return true;
}

function formatDate(dateStr) {
    if (!dateStr) {
        return '';
    }

    const date = new Date(dateStr);
    return date.toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
}

function dateFormat(date, format) {
    const map = {
        M: date.getMonth() + 1,
        d: date.getDate(),
        h: date.getHours(),
        m: date.getMinutes(),
        s: date.getSeconds(),
        q: Math.floor((date.getMonth() + 3) / 3),
        S: date.getMilliseconds()
    };

    return format.replace(/([yMdhmsqS])+/g, function(all, token) {
        let value = map[token];
        if (value !== undefined) {
            if (all.length > 1) {
                value = ('0' + value).slice(-2);
            }
            return value;
        }

        if (token === 'y') {
            return String(date.getFullYear()).slice(4 - all.length);
        }

        return all;
    });
}

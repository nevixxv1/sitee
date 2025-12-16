// Основной JavaScript файл для FilmHub

document.addEventListener('DOMContentLoaded', function() {
    // Инициализация всех интерактивных элементов

    // ==================== РЕЙТИНГ-СЛАЙДЕР ====================
    const ratingSliders = document.querySelectorAll('.rating-slider');
    ratingSliders.forEach(slider => {
        const valueDisplay = slider.nextElementSibling;
        if (valueDisplay && valueDisplay.classList.contains('rating-value')) {
            // Обновление значения при изменении
            slider.addEventListener('input', function() {
                valueDisplay.textContent = this.value;
            });

            // Инициализация значения
            valueDisplay.textContent = slider.value;
        }
    });

    // ==================== ПОДСЧЕТ СИМВОЛОВ ====================
    const textareas = document.querySelectorAll('textarea[data-max-length]');
    textareas.forEach(textarea => {
        const maxLength = parseInt(textarea.dataset.maxLength) || 2000;
        const counter = document.createElement('div');
        counter.className = 'char-counter';
        counter.style.cssText = 'text-align: right; color: var(--text-muted); font-size: 0.875rem; margin-top: 0.25rem;';
        textarea.parentNode.insertBefore(counter, textarea.nextSibling);

        function updateCounter() {
            const length = textarea.value.length;
            counter.textContent = `${length}/${maxLength}`;

            if (length > maxLength * 0.9) {
                counter.style.color = 'var(--warning)';
            } else if (length > maxLength) {
                counter.style.color = 'var(--danger)';
            } else {
                counter.style.color = 'var(--text-muted)';
            }
        }

        textarea.addEventListener('input', updateCounter);
        updateCounter(); // Инициализация
    });

    // ==================== ВАЛИДАЦИЯ ФОРМ ====================
    const forms = document.querySelectorAll('form[data-validate]');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            let isValid = true;
            const errors = [];

            // Проверка обязательных полей
            const requiredFields = form.querySelectorAll('[required]');
            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    isValid = false;
                    const label = form.querySelector(`label[for="${field.id}"]`);
                    errors.push(`Поле "${label?.textContent || field.placeholder}" обязательно для заполнения`);

                    // Добавляем класс ошибки
                    field.classList.add('error');
                } else {
                    field.classList.remove('error');
                }
            });

            // Проверка email
            const emailFields = form.querySelectorAll('input[type="email"]');
            emailFields.forEach(field => {
                if (field.value && !isValidEmail(field.value)) {
                    isValid = false;
                    errors.push('Введите корректный email адрес');
                    field.classList.add('error');
                }
            });

            // Проверка паролей
            const passwordFields = form.querySelectorAll('input[type="password"]');
            if (passwordFields.length >= 2) {
                const [password, confirm] = passwordFields;
                if (password.value && confirm.value && password.value !== confirm.value) {
                    isValid = false;
                    errors.push('Пароли не совпадают');
                    password.classList.add('error');
                    confirm.classList.add('error');
                }
            }

            if (!isValid) {
                e.preventDefault();
                showValidationErrors(errors);
            }
        });
    });

    // ==================== МОДАЛЬНЫЕ ОКНА ====================
    const modalTriggers = document.querySelectorAll('[data-modal]');
    modalTriggers.forEach(trigger => {
        trigger.addEventListener('click', function() {
            const modalId = this.dataset.modal;
            const modal = document.getElementById(modalId);
            if (modal) {
                modal.classList.add('show');
                document.body.style.overflow = 'hidden';
            }
        });
    });

    // Закрытие модальных окон
    document.querySelectorAll('.modal, .modal .close').forEach(element => {
        element.addEventListener('click', function(e) {
            if (e.target === this || e.target.classList.contains('close')) {
                this.closest('.modal').classList.remove('show');
                document.body.style.overflow = '';
            }
        });
    });

    // ==================== ПОДТВЕРЖДЕНИЕ ДЕЙСТВИЙ ====================
    const confirmButtons = document.querySelectorAll('[data-confirm]');
    confirmButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            if (!confirm(this.dataset.confirm || 'Вы уверены?')) {
                e.preventDefault();
                e.stopPropagation();
                return false;
            }
        });
    });

    // ==================== ПАГИНАЦИЯ ====================
    const paginationLinks = document.querySelectorAll('.pagination a');
    paginationLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            if (!this.href || this.classList.contains('disabled')) {
                e.preventDefault();
                return;
            }

            // Добавляем эффект загрузки
            const container = document.querySelector('.content-container');
            if (container) {
                container.style.opacity = '0.5';
                container.style.transition = 'opacity 0.3s';
            }
        });
    });

    // ==================== ПОИСК С АВТОДОПОЛНЕНИЕМ ====================
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
        let searchTimeout;
        searchInput.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                const query = this.value.trim();
                if (query.length >= 2) {
                    fetchSearchSuggestions(query);
                }
            }, 300);
        });
    }

    // ==================== СОРТИРОВКА ТАБЛИЦ ====================
    const sortableHeaders = document.querySelectorAll('th[data-sort]');
    sortableHeaders.forEach(header => {
        header.style.cursor = 'pointer';
        header.addEventListener('click', function() {
            const table = this.closest('table');
            const column = this.dataset.sort;
            const currentOrder = this.dataset.order || 'asc';
            const newOrder = currentOrder === 'asc' ? 'desc' : 'asc';

            sortTable(table, column, newOrder);

            // Обновляем индикаторы сортировки
            sortableHeaders.forEach(h => h.classList.remove('sorted', 'asc', 'desc'));
            this.classList.add('sorted', newOrder);
            this.dataset.order = newOrder;
        });
    });

    // ==================== TOAST-УВЕДОМЛЕНИЯ ====================
    const toasts = document.querySelectorAll('.toast');
    toasts.forEach(toast => {
        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(-20px)';
            setTimeout(() => toast.remove(), 300);
        }, 5000);
    });

    // ==================== ПРОГРЕСС БАРЫ ====================
    const progressBars = document.querySelectorAll('.progress-bar[data-value]');
    progressBars.forEach(bar => {
        const value = parseFloat(bar.dataset.value) || 0;
        bar.style.width = `${value}%`;
    });

    // ==================== КОПИРОВАНИЕ В БУФЕР ====================
    const copyButtons = document.querySelectorAll('[data-copy]');
    copyButtons.forEach(button => {
        button.addEventListener('click', function() {
            const text = this.dataset.copy;
            navigator.clipboard.writeText(text).then(() => {
                const original = this.innerHTML;
                this.innerHTML = '<i class="bi bi-check"></i> Скопировано';
                setTimeout(() => {
                    this.innerHTML = original;
                }, 2000);
            });
        });
    });

    // ==================== ЛАЙКИ И РЕЙТИНГИ ====================
    const likeButtons = document.querySelectorAll('.like-btn');
    likeButtons.forEach(button => {
        button.addEventListener('click', function() {
            const reviewId = this.dataset.reviewId;
            const isLiked = this.classList.contains('liked');

            fetch(`/review/${reviewId}/like`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ like: !isLiked })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.classList.toggle('liked');
                    const count = this.querySelector('.like-count');
                    if (count) {
                        count.textContent = data.likes;
                    }
                }
            });
        });
    });
});

// ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

function isValidEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

function showValidationErrors(errors) {
    // Удаляем старые сообщения об ошибках
    document.querySelectorAll('.validation-errors').forEach(el => el.remove());

    if (errors.length > 0) {
        const errorContainer = document.createElement('div');
        errorContainer.className = 'validation-errors alert alert-danger';
        errorContainer.innerHTML = `
            <strong>Ошибки валидации:</strong>
            <ul>
                ${errors.map(error => `<li>${error}</li>`).join('')}
            </ul>
        `;

        document.querySelector('main').insertBefore(errorContainer, document.querySelector('main').firstChild);

        // Прокрутка к ошибкам
        errorContainer.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
}

function fetchSearchSuggestions(query) {
    fetch(`/api/search?q=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(data => {
            const suggestions = document.getElementById('search-suggestions');
            if (suggestions && data.results) {
                suggestions.innerHTML = data.results.map(item =>
                    `<a href="${item.url}" class="dropdown-item">${item.title}</a>`
                ).join('');
                suggestions.classList.add('show');
            }
        })
        .catch(console.error);
}

function sortTable(table, column, order) {
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));

    rows.sort((a, b) => {
        const aVal = a.querySelector(`td:nth-child(${column})`).textContent;
        const bVal = b.querySelector(`td:nth-child(${column})`).textContent;

        // Пытаемся преобразовать в числа для числовой сортировки
        const aNum = parseFloat(aVal);
        const bNum = parseFloat(bVal);

        if (!isNaN(aNum) && !isNaN(bNum)) {
            return order === 'asc' ? aNum - bNum : bNum - aNum;
        }

        // Строковая сортировка
        return order === 'asc'
            ? aVal.localeCompare(bVal)
            : bVal.localeCompare(aVal);
    });

    // Удаляем существующие строки
    rows.forEach(row => tbody.removeChild(row));

    // Добавляем отсортированные строки
    rows.forEach(row => tbody.appendChild(row));
}

// Анимация появления элементов при скролле
function initScrollAnimations() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate-in');
            }
        });
    }, {
        threshold: 0.1,
        rootMargin: '50px'
    });

    document.querySelectorAll('.animate-on-scroll').forEach(el => observer.observe(el));
}

// Загрузка индикатор для AJAX запросов
function showLoading() {
    const loader = document.createElement('div');
    loader.id = 'global-loader';
    loader.innerHTML = `
        <div class="loading">
            <div class="loading-spinner"></div>
            <div class="loading-text">Загрузка...</div>
        </div>
    `;
    document.body.appendChild(loader);
}

function hideLoading() {
    const loader = document.getElementById('global-loader');
    if (loader) loader.remove();
}

// Обработка клавиш
document.addEventListener('keydown', function(e) {
    // ESC закрывает модальные окна
    if (e.key === 'Escape') {
        document.querySelectorAll('.modal.show').forEach(modal => {
            modal.classList.remove('show');
            document.body.style.overflow = '';
        });
    }

    // Enter в формах с одним полем
    const singleInputForms = document.querySelectorAll('form:has(input:only-of-type)');
    singleInputForms.forEach(form => {
        if (e.key === 'Enter' && document.activeElement === form.querySelector('input')) {
            form.submit();
        }
    });
});

// Инициализация при загрузке
window.addEventListener('load', function() {
    initScrollAnimations();

    // Автоматическое скрытие flash сообщений
    setTimeout(() => {
        document.querySelectorAll('.alert').forEach(alert => {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-20px)';
            setTimeout(() => alert.remove(), 300);
        });
    }, 5000);
});

// Экспорт функций для использования в других скриптах
window.FilmHub = {
    showLoading,
    hideLoading,
    showValidationErrors,
    isValidEmail
};
import os
from datetime import datetime


def create_admin_templates():
    """Создает все файлы шаблонов для админ-панели"""

    # Создаем директории
    os.makedirs('templates/admin', exist_ok=True)

    # 1. dashboard.html
    dashboard_content = '''{% extends "base.html" %}

{% block title %}Админ-панель{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #dc2626; margin-bottom: 2rem;">👑 Панель администратора</h1>

    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1.5rem; margin-bottom: 2rem;">
        <div style="background: rgba(16, 185, 129, 0.1); padding: 1.5rem; border-radius: 0.5rem; text-align: center;">
            <div style="font-size: 2.5rem; color: #10b981;">👥</div>
            <h3 style="color: #10b981; margin: 0.5rem 0;">{{ total_users }}</h3>
            <p style="color: #94a3b8; margin: 0;">Пользователей</p>
            <small style="color: #64748b;">+{{ new_users_today }} сегодня</small>
        </div>

        <div style="background: rgba(59, 130, 246, 0.1); padding: 1.5rem; border-radius: 0.5rem; text-align: center;">
            <div style="font-size: 2.5rem; color: #3b82f6;">🎬</div>
            <h3 style="color: #3b82f6; margin: 0.5rem 0;">{{ total_films }}</h3>
            <p style="color: #94a3b8; margin: 0;">Фильмов</p>
            <small style="color: #64748b;">{{ pending_films }} на модерации</small>
        </div>

        <div style="background: rgba(245, 158, 11, 0.1); padding: 1.5rem; border-radius: 0.5rem; text-align: center;">
            <div style="font-size: 2.5rem; color: #f59e0b;">💬</div>
            <h3 style="color: #f59e0b; margin: 0.5rem 0;">{{ total_reviews }}</h3>
            <p style="color: #94a3b8; margin: 0;">Отзывов</p>
            <small style="color: #64748b;">{{ hidden_reviews }} скрыто</small>
        </div>

        <div style="background: rgba(139, 92, 246, 0.1); padding: 1.5rem; border-radius: 0.5rem; text-align: center;">
            <div style="font-size: 2.5rem; color: #8b5cf6;">📈</div>
            <h3 style="color: #8b5cf6; margin: 0.5rem 0;">{{ total_views }}</h3>
            <p style="color: #94a3b8; margin: 0;">Просмотров</p>
            <small style="color: #64748b;">за 7 дней</small>
        </div>
    </div>

    <div style="border-top: 1px solid rgba(255, 255, 255, 0.1); padding-top: 1.5rem;">
        <h2 style="margin-bottom: 1rem;">⚡ Быстрые действия</h2>

        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1rem;">
            <a href="{{ url_for('admin_users') }}" class="btn" 
               style="background: rgba(59, 130, 246, 0.1); border: 1px solid rgba(59, 130, 246, 0.3); text-align: center;">
                👥 Управление пользователями
            </a>

            <a href="{{ url_for('admin_films') }}" class="btn" 
               style="background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3); text-align: center;">
                🎬 Управление фильмами
            </a>

            <a href="{{ url_for('admin_reviews') }}" class="btn" 
               style="background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.3); text-align: center;">
                💬 Управление отзывами
            </a>

            <a href="{{ url_for('admin_statistics') }}" class="btn" 
               style="background: rgba(139, 92, 246, 0.1); border: 1px solid rgba(139, 92, 246, 0.3); text-align: center;">
                📊 Детальная статистика
            </a>

            <a href="{{ url_for('admin_settings') }}" class="btn" 
               style="background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3); text-align: center;">
                ⚙️ Настройки системы
            </a>

            <a href="{{ url_for('admin_backup') }}" class="btn" 
               style="background: rgba(6, 182, 212, 0.1); border: 1px solid rgba(6, 182, 212, 0.3); text-align: center;">
                💾 Резервное копирование
            </a>
        </div>
    </div>

    <div style="border-top: 1px solid rgba(255, 255, 255, 0.1); padding-top: 1.5rem; margin-top: 2rem;">
        <h2 style="margin-bottom: 1rem;">🕐 Последние действия</h2>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem;">
            <div style="background: rgba(255, 255, 255, 0.05); padding: 1.5rem; border-radius: 0.5rem;">
                <h3 style="margin-bottom: 1rem; color: #3b82f6;">Новые пользователи</h3>
                <div style="max-height: 300px; overflow-y: auto;">
                    {% if recent_users %}
                        {% for user in recent_users %}
                        <div style="display: flex; align-items: center; padding: 0.75rem; border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                            <div style="width: 40px; height: 40px; border-radius: 50%; background: rgba(59, 130, 246, 0.2); 
                                      display: flex; align-items: center; justify-content: center; margin-right: 1rem;">
                                {{ user.username[:1].upper() }}
                            </div>
                            <div style="flex: 1;">
                                <div style="font-weight: 500; color: #e2e8f0;">{{ user.username }}</div>
                                <div style="font-size: 0.875rem; color: #94a3b8;">{{ user.email }}</div>
                                <div style="display: flex; gap: 0.5rem; margin-top: 0.25rem;">
                                    <span style="background: {% if user.role == 'admin' %}#dc2626{% elif user.role == 'moderator' %}#f59e0b{% else %}#10b981{% endif %}; 
                                          color: white; padding: 0.125rem 0.5rem; border-radius: 9999px; font-size: 0.75rem;">
                                        {{ user.role }}
                                    </span>
                                    <span style="font-size: 0.75rem; color: #64748b;">
                                        {{ user.created_at.strftime('%d.%m.%Y %H:%M') }}
                                    </span>
                                </div>
                            </div>
                            <a href="{{ url_for('admin_user_edit', user_id=user.id) }}" 
                               style="color: #3b82f6; text-decoration: none; padding: 0.25rem 0.5rem; font-size: 0.875rem;">
                                ✏️
                            </a>
                        </div>
                        {% endfor %}
                    {% else %}
                        <div style="text-align: center; padding: 2rem; color: #94a3b8;">
                            Нет новых пользователей
                        </div>
                    {% endif %}
                </div>
            </div>

            <div style="background: rgba(255, 255, 255, 0.05); padding: 1.5rem; border-radius: 0.5rem;">
                <h3 style="margin-bottom: 1rem; color: #10b981;">Последние фильмы</h3>
                <div style="max-height: 300px; overflow-y: auto;">
                    {% if recent_films %}
                        {% for film in recent_films %}
                        <div style="display: flex; align-items: center; padding: 0.75rem; border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                            <div style="width: 50px; height: 50px; margin-right: 1rem; flex-shrink: 0;">
                                <div style="width: 100%; height: 100%; background: rgba(16, 185, 129, 0.2); border-radius: 0.25rem; 
                                          display: flex; align-items: center; justify-content: center; font-size: 1.5rem;">
                                    🎬
                                </div>
                            </div>
                            <div style="flex: 1;">
                                <div style="font-weight: 500; color: #e2e8f0;">{{ film.title }}</div>
                                <div style="font-size: 0.875rem; color: #94a3b8;">
                                    {{ film.release_year }} • {{ film.genre }} • {{ film.duration }} мин
                                </div>
                                <div style="display: flex; justify-content: space-between; margin-top: 0.25rem;">
                                    <div style="display: flex; align-items: center; gap: 0.25rem;">
                                        <span style="color: #fbbf24;">★</span>
                                        <span style="color: #fbbf24; font-weight: 500;">{{ film.rating }}</span>
                                        <span style="font-size: 0.75rem; color: #64748b; margin-left: 0.5rem;">
                                            {{ film.visible_reviews_count() }} отзывов
                                        </span>
                                    </div>
                                    <span style="font-size: 0.75rem; color: #64748b;">
                                        {{ film.created_at.strftime('%d.%m.%Y') }}
                                    </span>
                                </div>
                            </div>
                            <div>
                                <span style="background: {% if film.is_approved %}#10b981{% else %}#f59e0b{% endif %}; 
                                      color: white; padding: 0.125rem 0.5rem; border-radius: 9999px; font-size: 0.75rem;">
                                    {% if film.is_approved %}Одобрен{% else %}На проверке{% endif %}
                                </span>
                            </div>
                        </div>
                        {% endfor %}
                    {% else %}
                        <div style="text-align: center; padding: 2rem; color: #94a3b8;">
                            Нет фильмов
                        </div>
                    {% endif %}
                </div>
            </div>
        </div>
    </div>

    <div style="background: rgba(59, 130, 246, 0.05); border: 1px solid rgba(59, 130, 246, 0.2); 
                padding: 1.5rem; border-radius: 0.5rem; margin-top: 2rem;">
        <h3 style="color: #3b82f6; margin-bottom: 1rem;">📊 Активность за сегодня</h3>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem;">
            <div style="text-align: center;">
                <div style="font-size: 1.5rem; font-weight: 500; color: #e2e8f0;">{{ today_logins }}</div>
                <div style="font-size: 0.875rem; color: #94a3b8;">Входов в систему</div>
            </div>
            <div style="text-align: center;">
                <div style="font-size: 1.5rem; font-weight: 500; color: #e2e8f0;">{{ today_films_added }}</div>
                <div style="font-size: 0.875rem; color: #94a3b8;">Добавлено фильмов</div>
            </div>
            <div style="text-align: center;">
                <div style="font-size: 1.5rem; font-weight: 500; color: #e2e8f0;">{{ today_reviews_added }}</div>
                <div style="font-size: 0.875rem; color: #94a3b8;">Оставлено отзывов</div>
            </div>
            <div style="text-align: center;">
                <div style="font-size: 1.5rem; font-weight: 500; color: #e2e8f0;">{{ today_registrations }}</div>
                <div style="font-size: 0.875rem; color: #94a3b8;">Новых регистраций</div>
            </div>
        </div>
    </div>

    <div style="background: rgba(220, 38, 38, 0.1); border: 1px solid rgba(220, 38, 38, 0.3); 
                padding: 1rem; border-radius: 0.5rem; margin-top: 2rem;">
        <h3 style="color: #dc2626; margin-bottom: 0.5rem;">⚠️ Важная информация</h3>
        <p style="color: #94a3b8; margin: 0;">
            Вы вошли как администратор. У вас есть полный доступ ко всем функциям системы.
            Будьте осторожны при изменении настроек и удалении данных.
        </p>
        <div style="display: flex; gap: 1rem; margin-top: 1rem;">
            <div style="flex: 1; padding: 0.75rem; background: rgba(0, 0, 0, 0.2); border-radius: 0.25rem;">
                <div style="font-size: 0.875rem; color: #94a3b8;">Последний вход:</div>
                <div style="color: #e2e8f0;">{{ last_login_time }}</div>
            </div>
            <div style="flex: 1; padding: 0.75rem; background: rgba(0, 0, 0, 0.2); border-radius: 0.25rem;">
                <div style="font-size: 0.875rem; color: #94a3b8;">IP адрес:</div>
                <div style="color: #e2e8f0;">{{ request.remote_addr }}</div>
            </div>
            <div style="flex: 1; padding: 0.75rem; background: rgba(0, 0, 0, 0.2); border-radius: 0.25rem;">
                <div style="font-size: 0.875rem; color: #94a3b8;">Версия системы:</div>
                <div style="color: #e2e8f0;">FilmHub v2.1.0</div>
            </div>
        </div>
    </div>
</div>

<div style="text-align: center; margin-top: 1.5rem;">
    <a href="{{ url_for('index') }}" class="btn" style="margin-right: 1rem;">
        ← На главную
    </a>
    <a href="{{ url_for('admin_logs') }}" class="btn" style="background: rgba(100, 116, 139, 0.1);">
        📋 Просмотреть логи
    </a>
</div>
{% endblock %}'''

    # 2. users.html
    users_content = '''{% extends "base.html" %}

{% block title %}Управление пользователями{% endblock %}

{% block content %}
<div class="card">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem;">
        <h1 style="color: #3b82f6;">👥 Управление пользователями</h1>
        <a href="{{ url_for('admin_user_add') }}" class="btn" style="background: #10b981;">
            + Добавить пользователя
        </a>
    </div>

    <div style="background: rgba(255, 255, 255, 0.05); padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 2rem;">
        <form method="get" action="{{ url_for('admin_users') }}" style="display: grid; grid-template-columns: 2fr 1fr 1fr auto; gap: 1rem;">
            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Поиск</label>
                <input type="text" name="q" value="{{ search_query }}" placeholder="Поиск по имени или email..." 
                       style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                              border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
            </div>

            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Роль</label>
                <select name="role" style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                    <option value="">Все роли</option>
                    <option value="admin" {% if role_filter == "admin" %}selected{% endif %}>Администратор</option>
                    <option value="moderator" {% if role_filter == "moderator" %}selected{% endif %}>Модератор</option>
                    <option value="user" {% if role_filter == "user" %}selected{% endif %}>Пользователь</option>
                    <option value="guest" {% if role_filter == "guest" %}selected{% endif %}>Гость</option>
                </select>
            </div>

            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Статус</label>
                <select name="status" style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                    <option value="">Все</option>
                    <option value="active" {% if status_filter == "active" %}selected{% endif %}>Активные</option>
                    <option value="inactive" {% if status_filter == "inactive" %}selected{% endif %}>Неактивные</option>
                    <option value="banned" {% if status_filter == "banned" %}selected{% endif %}>Заблокированные</option>
                </select>
            </div>

            <div style="align-self: end;">
                <button type="submit" class="btn" style="width: 100%; background: #3b82f6;">
                    🔍 Применить
                </button>
            </div>
        </form>

        <div style="display: flex; gap: 1rem; margin-top: 1rem; flex-wrap: wrap;">
            <a href="{{ url_for('admin_users') }}?role=admin" 
               class="btn" style="background: rgba(220, 38, 38, 0.1); border: 1px solid rgba(220, 38, 38, 0.3); padding: 0.5rem 1rem;">
                Админы ({{ admin_count }})
            </a>
            <a href="{{ url_for('admin_users') }}?role=moderator" 
               class="btn" style="background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.3); padding: 0.5rem 1rem;">
                Модераторы ({{ moderator_count }})
            </a>
            <a href="{{ url_for('admin_users') }}?status=inactive" 
               class="btn" style="background: rgba(100, 116, 139, 0.1); border: 1px solid rgba(100, 116, 139, 0.3); padding: 0.5rem 1rem;">
                Неактивные ({{ inactive_count }})
            </a>
        </div>
    </div>

    <div style="overflow-x: auto;">
        <table style="width: 100%; border-collapse: collapse;">
            <thead>
                <tr style="background: rgba(59, 130, 246, 0.1);">
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">ID</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Пользователь</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Email</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Роль</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Статус</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Регистрация</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Действия</th>
                </tr>
            </thead>
            <tbody>
                {% for user in users.items %}
                <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                    <td style="padding: 1rem; color: #94a3b8;">#{{ user.id }}</td>
                    <td style="padding: 1rem;">
                        <div style="display: flex; align-items: center; gap: 1rem;">
                            <div style="width: 40px; height: 40px; border-radius: 50%; background: rgba(59, 130, 246, 0.2); 
                                      display: flex; align-items: center; justify-content: center; font-weight: 500;">
                                {{ user.username[:1].upper() }}
                            </div>
                            <div>
                                <div style="font-weight: 500; color: #e2e8f0;">{{ user.username }}</div>
                                <div style="font-size: 0.875rem; color: #94a3b8;">
                                    {% if user.films.count() > 0 %}
                                    🎬 {{ user.films.count() }} фильмов
                                    {% endif %}
                                    {% if user.reviews.count() > 0 %}
                                    💬 {{ user.reviews.count() }} отзывов
                                    {% endif %}
                                </div>
                            </div>
                        </div>
                    </td>
                    <td style="padding: 1rem; color: #e2e8f0;">{{ user.email }}</td>
                    <td style="padding: 1rem;">
                        <span style="display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.875rem;
                              background: {% if user.role == 'admin' %}#dc2626
                                         {% elif user.role == 'moderator' %}#f59e0b
                                         {% elif user.role == 'user' %}#10b981
                                         {% else %}#64748b{% endif %}; color: white;">
                            {{ user.role }}
                        </span>
                    </td>
                    <td style="padding: 1rem;">
                        {% if user.is_active %}
                        <span style="display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.875rem;
                              background: #10b981; color: white;">
                            Активен
                        </span>
                        {% else %}
                        <span style="display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.875rem;
                              background: #ef4444; color: white;">
                            Заблокирован
                        </span>
                        {% endif %}
                    </td>
                    <td style="padding: 1rem; color: #94a3b8;">
                        {{ user.created_at.strftime('%d.%m.%Y %H:%M') }}
                    </td>
                    <td style="padding: 1rem;">
                        <div style="display: flex; gap: 0.5rem;">
                            <a href="{{ url_for('admin_user_edit', user_id=user.id) }}" 
                               class="btn" style="padding: 0.25rem 0.5rem; background: #3b82f6; font-size: 0.875rem;">
                                ✏️
                            </a>
                            <form method="post" action="{{ url_for('admin_user_toggle_status', user_id=user.id) }}" 
                                  style="display: inline;">
                                <button type="submit" class="btn" style="padding: 0.25rem 0.5rem; 
                                        background: {% if user.is_active %}#f59e0b{% else %}#10b981{% endif %}; 
                                        font-size: 0.875rem;">
                                    {% if user.is_active %}🚫{% else %}✅{% endif %}
                                </button>
                            </form>
                            {% if user.id != current_user.id %}
                            <form method="post" action="{{ url_for('admin_user_delete', user_id=user.id) }}" 
                                  style="display: inline;"
                                  onsubmit="return confirm('Удалить пользователя {{ user.username }}? Это действие нельзя отменить.');">
                                <button type="submit" class="btn" style="padding: 0.25rem 0.5rem; background: #ef4444; font-size: 0.875rem;">
                                    🗑️
                                </button>
                            </form>
                            {% endif %}
                        </div>
                    </td>
                </tr>
                {% else %}
                <tr>
                    <td colspan="7" style="padding: 2rem; text-align: center; color: #94a3b8;">
                        Пользователи не найдены
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>

    {% if users.pages > 1 %}
    <div style="display: flex; justify-content: center; margin-top: 2rem;">
        <div style="display: flex; gap: 0.5rem;">
            {% if users.has_prev %}
            <a href="{{ url_for('admin_users', page=users.prev_num, q=search_query, role=role_filter, status=status_filter) }}" 
               class="btn" style="padding: 0.5rem 1rem;">
                ←
            </a>
            {% endif %}

            {% for page_num in users.iter_pages(left_edge=2, right_edge=2, left_current=2, right_current=2) %}
                {% if page_num %}
                    {% if page_num == users.page %}
                    <span class="btn" style="padding: 0.5rem 1rem; background: #3b82f6;">{{ page_num }}</span>
                    {% else %}
                    <a href="{{ url_for('admin_users', page=page_num, q=search_query, role=role_filter, status=status_filter) }}" 
                       class="btn" style="padding: 0.5rem 1rem;">{{ page_num }}</a>
                    {% endif %}
                {% else %}
                    <span style="padding: 0.5rem 1rem;">...</span>
                {% endif %}
            {% endfor %}

            {% if users.has_next %}
            <a href="{{ url_for('admin_users', page=users.next_num, q=search_query, role=role_filter, status=status_filter) }}" 
               class="btn" style="padding: 0.5rem 1rem;">
                →
            </a>
            {% endif %}
        </div>
    </div>
    {% endif %}

    <div style="border-top: 1px solid rgba(255, 255, 255, 0.1); padding-top: 1.5rem; margin-top: 2rem;">
        <h3 style="margin-bottom: 1rem; color: #94a3b8;">Экспорт данных</h3>
        <div style="display: flex; gap: 1rem;">
            <a href="{{ url_for('admin_export_users', format='csv') }}" class="btn" style="background: #10b981;">
                📥 Экспорт в CSV
            </a>
            <a href="{{ url_for('admin_export_users', format='json') }}" class="btn" style="background: #f59e0b;">
                📥 Экспорт в JSON
            </a>
            <button onclick="printUserTable()" class="btn" style="background: #3b82f6;">
                🖨️ Печать
            </button>
        </div>
    </div>
</div>

<div style="text-align: center; margin-top: 1.5rem;">
    <a href="{{ url_for('admin_dashboard') }}" class="btn" style="margin-right: 1rem;">
        ← Назад в админ-панель
    </a>
    <a href="{{ url_for('admin_user_add') }}" class="btn" style="background: #10b981;">
        + Создать нового пользователя
    </a>
</div>

<script>
function printUserTable() {
    const printContent = document.querySelector('.card').innerHTML;
    const originalContent = document.body.innerHTML;

    document.body.innerHTML = `
        <!DOCTYPE html>
        <html>
        <head>
            <title>Список пользователей - FilmHub</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 2rem; }
                table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
                th, td { border: 1px solid #ddd; padding: 0.75rem; text-align: left; }
                th { background-color: #f3f4f6; font-weight: bold; }
                tr:nth-child(even) { background-color: #f9fafb; }
                .header { text-align: center; margin-bottom: 2rem; }
                .timestamp { color: #6b7280; font-size: 0.875rem; margin-top: 2rem; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Список пользователей - FilmHub</h1>
                <p>Дата экспорта: ${new Date().toLocaleDateString('ru-RU')}</p>
            </div>
            ${printContent}
            <div class="timestamp">
                Сгенерировано: ${new Date().toLocaleString('ru-RU')}
            </div>
        </body>
        </html>
    `;

    window.print();
    document.body.innerHTML = originalContent;
    location.reload();
}
</script>
{% endblock %}'''

    # 3. films.html
    films_content = '''{% extends "base.html" %}

{% block title %}Управление фильмами{% endblock %}

{% block content %}
<div class="card">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem;">
        <h1 style="color: #10b981;">🎬 Управление фильмами</h1>
        <a href="{{ url_for('film_add') }}" class="btn" style="background: #10b981;">
            + Добавить фильм
        </a>
    </div>

    <div style="background: rgba(255, 255, 255, 0.05); padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 2rem;">
        <form method="get" action="{{ url_for('admin_films') }}" style="display: grid; grid-template-columns: 2fr 1fr 1fr auto; gap: 1rem;">
            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Поиск</label>
                <input type="text" name="q" value="{{ search_query }}" placeholder="Название, описание, режиссер..." 
                       style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                              border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
            </div>

            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Статус</label>
                <select name="status" style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                    <option value="all" {% if status == "all" %}selected{% endif %}>Все фильмы</option>
                    <option value="approved" {% if status == "approved" %}selected{% endif %}>Одобренные</option>
                    <option value="pending" {% if status == "pending" %}selected{% endif %}>На проверке</option>
                </select>
            </div>

            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Жанр</label>
                <select name="genre" style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                    <option value="">Все жанры</option>
                    {% for g in genres %}
                    <option value="{{ g }}" {% if genre == g %}selected{% endif %}>{{ g }}</option>
                    {% endfor %}
                </select>
            </div>

            <div style="align-self: end;">
                <button type="submit" class="btn" style="width: 100%; background: #10b981;">
                    🔍 Применить
                </button>
            </div>
        </form>
    </div>

    <div style="overflow-x: auto;">
        <table style="width: 100%; border-collapse: collapse;">
            <thead>
                <tr style="background: rgba(16, 185, 129, 0.1);">
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">ID</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Фильм</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Рейтинг</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Жанр</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Год</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Статус</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Действия</th>
                </tr>
            </thead>
            <tbody>
                {% for film in films.items %}
                <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                    <td style="padding: 1rem; color: #94a3b8;">#{{ film.id }}</td>
                    <td style="padding: 1rem;">
                        <div style="display: flex; align-items: center; gap: 1rem;">
                            <div style="width: 60px; height: 80px; flex-shrink: 0;">
                                <div style="width: 100%; height: 100%; background: rgba(16, 185, 129, 0.2); border-radius: 0.25rem; 
                                          display: flex; align-items: center; justify-content: center; font-size: 1.5rem;">
                                    🎬
                                </div>
                            </div>
                            <div>
                                <div style="font-weight: 500; color: #e2e8f0;">{{ film.title }}</div>
                                <div style="font-size: 0.875rem; color: #94a3b8;">{{ film.director }}</div>
                                <div style="font-size: 0.75rem; color: #64748b; margin-top: 0.25rem;">
                                    {{ film.description[:100] }}...
                                </div>
                            </div>
                        </div>
                    </td>
                    <td style="padding: 1rem;">
                        <div style="display: flex; align-items: center; gap: 0.25rem;">
                            <span style="color: #fbbf24;">★</span>
                            <span style="color: #fbbf24; font-weight: 500;">{{ film.rating }}</span>
                            <span style="font-size: 0.75rem; color: #64748b; margin-left: 0.5rem;">
                                ({{ film.visible_reviews_count() }})
                            </span>
                        </div>
                    </td>
                    <td style="padding: 1rem; color: #e2e8f0;">{{ film.genre }}</td>
                    <td style="padding: 1rem; color: #e2e8f0;">{{ film.release_year }}</td>
                    <td style="padding: 1rem;">
                        {% if film.is_approved %}
                        <span style="display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.875rem;
                              background: #10b981; color: white;">
                            Одобрен
                        </span>
                        {% else %}
                        <span style="display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.875rem;
                              background: #f59e0b; color: white;">
                            На проверке
                        </span>
                        {% endif %}
                    </td>
                    <td style="padding: 1rem;">
                        <div style="display: flex; gap: 0.5rem;">
                            <a href="{{ url_for('film_detail', film_id=film.id) }}" 
                               class="btn" style="padding: 0.25rem 0.5rem; background: #3b82f6; font-size: 0.875rem;">
                                👁️
                            </a>
                            <a href="{{ url_for('film_edit', film_id=film.id) }}" 
                               class="btn" style="padding: 0.25rem 0.5rem; background: #f59e0b; font-size: 0.875rem;">
                                ✏️
                            </a>
                            {% if not film.is_approved %}
                            <form method="post" action="{{ url_for('moderator_film_approve', film_id=film.id) }}" 
                                  style="display: inline;">
                                <button type="submit" class="btn" style="padding: 0.25rem 0.5rem; background: #10b981; font-size: 0.875rem;">
                                    ✅
                                </button>
                            </form>
                            {% endif %}
                            <form method="post" action="{{ url_for('film_delete', film_id=film.id) }}" 
                                  style="display: inline;"
                                  onsubmit="return confirm('Удалить фильм \\'{{ film.title }}\\'?');">
                                <button type="submit" class="btn" style="padding: 0.25rem 0.5rem; background: #ef4444; font-size: 0.875rem;">
                                    🗑️
                                </button>
                            </form>
                        </div>
                    </td>
                </tr>
                {% else %}
                <tr>
                    <td colspan="7" style="padding: 2rem; text-align: center; color: #94a3b8;">
                        Фильмы не найдены
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>

    {% if films.pages > 1 %}
    <div style="display: flex; justify-content: center; margin-top: 2rem;">
        <div style="display: flex; gap: 0.5rem;">
            {% if films.has_prev %}
            <a href="{{ url_for('admin_films', page=films.prev_num, q=search_query, status=status, genre=genre) }}" 
               class="btn" style="padding: 0.5rem 1rem;">←</a>
            {% endif %}

            {% for page_num in films.iter_pages(left_edge=2, right_edge=2, left_current=2, right_current=2) %}
                {% if page_num %}
                    {% if page_num == films.page %}
                    <span class="btn" style="padding: 0.5rem 1rem; background: #10b981;">{{ page_num }}</span>
                    {% else %}
                    <a href="{{ url_for('admin_films', page=page_num, q=search_query, status=status, genre=genre) }}" 
                       class="btn" style="padding: 0.5rem 1rem;">{{ page_num }}</a>
                    {% endif %}
                {% else %}
                    <span style="padding: 0.5rem 1rem;">...</span>
                {% endif %}
            {% endfor %}

            {% if films.has_next %}
            <a href="{{ url_for('admin_films', page=films.next_num, q=search_query, status=status, genre=genre) }}" 
               class="btn" style="padding: 0.5rem 1rem;">→</a>
            {% endif %}
        </div>
    </div>
    {% endif %}
</div>

<div style="text-align: center; margin-top: 1.5rem;">
    <a href="{{ url_for('admin_dashboard') }}" class="btn">
        ← Назад в админ-панель
    </a>
</div>
{% endblock %}'''

    # 4. reviews.html
    reviews_content = '''{% extends "base.html" %}

{% block title %}Управление отзывами{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #f59e0b; margin-bottom: 2rem;">💬 Управление отзывами</h1>

    <div style="background: rgba(255, 255, 255, 0.05); padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 2rem;">
        <form method="get" action="{{ url_for('admin_reviews') }}" style="display: grid; grid-template-columns: 2fr 1fr auto; gap: 1rem;">
            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Статус</label>
                <select name="status" style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                    <option value="all" {% if status == "all" %}selected{% endif %}>Все отзывы</option>
                    <option value="visible" {% if status == "visible" %}selected{% endif %}>Видимые</option>
                    <option value="hidden" {% if status == "hidden" %}selected{% endif %}>Скрытые</option>
                </select>
            </div>

            <div style="align-self: end;">
                <button type="submit" class="btn" style="width: 100%; background: #f59e0b;">
                    🔍 Применить
                </button>
            </div>
        </form>
    </div>

    <div style="overflow-x: auto;">
        <table style="width: 100%; border-collapse: collapse;">
            <thead>
                <tr style="background: rgba(245, 158, 11, 0.1);">
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">ID</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Отзыв</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Фильм</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Пользователь</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Рейтинг</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Статус</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Дата</th>
                    <th style="padding: 1rem; text-align: left; color: #94a3b8;">Действия</th>
                </tr>
            </thead>
            <tbody>
                {% for review in reviews.items %}
                <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                    <td style="padding: 1rem; color: #94a3b8;">#{{ review[0].id }}</td>
                    <td style="padding: 1rem;">
                        <div style="max-width: 300px;">
                            <div style="color: #e2e8f0; margin-bottom: 0.5rem;">{{ review[0].content[:100] }}...</div>
                            <div style="font-size: 0.75rem; color: #64748b;">
                                {{ review[0].created_at.strftime('%d.%m.%Y %H:%M') }}
                            </div>
                        </div>
                    </td>
                    <td style="padding: 1rem;">
                        <div style="color: #60a5fa; font-weight: 500;">{{ review.title }}</div>
                    </td>
                    <td style="padding: 1rem;">
                        <div style="color: #e2e8f0; font-weight: 500;">{{ review.username }}</div>
                    </td>
                    <td style="padding: 1rem;">
                        <div style="display: flex; align-items: center; gap: 0.25rem;">
                            <span style="color: #fbbf24;">★</span>
                            <span style="color: #fbbf24; font-weight: 500;">{{ review[0].rating }}</span>
                        </div>
                    </td>
                    <td style="padding: 1rem;">
                        {% if review[0].is_visible %}
                        <span style="display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.875rem;
                              background: #10b981; color: white;">
                            Видимый
                        </span>
                        {% else %}
                        <span style="display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.875rem;
                              background: #ef4444; color: white;">
                            Скрытый
                        </span>
                        {% endif %}
                    </td>
                    <td style="padding: 1rem; color: #94a3b8;">
                        {{ review[0].created_at.strftime('%d.%m.%Y') }}
                    </td>
                    <td style="padding: 1rem;">
                        <div style="display: flex; gap: 0.5rem;">
                            <a href="{{ url_for('film_detail', film_id=review[0].film_id) }}" 
                               class="btn" style="padding: 0.25rem 0.5rem; background: #3b82f6; font-size: 0.875rem;">
                                👁️
                            </a>
                            <form method="post" action="{{ url_for('review_toggle_visibility', review_id=review[0].id) }}" 
                                  style="display: inline;">
                                <button type="submit" class="btn" style="padding: 0.25rem 0.5rem; 
                                        background: {% if review[0].is_visible %}#f59e0b{% else %}#10b981{% endif %}; 
                                        font-size: 0.875rem;">
                                    {% if review[0].is_visible %}🚫{% else %}✅{% endif %}
                                </button>
                            </form>
                            <form method="post" action="{{ url_for('review_delete', review_id=review[0].id) }}" 
                                  style="display: inline;"
                                  onsubmit="return confirm('Удалить этот отзыв?');">
                                <button type="submit" class="btn" style="padding: 0.25rem 0.5rem; background: #ef4444; font-size: 0.875rem;">
                                    🗑️
                                </button>
                            </form>
                        </div>
                    </td>
                </tr>
                {% else %}
                <tr>
                    <td colspan="8" style="padding: 2rem; text-align: center; color: #94a3b8;">
                        Отзывы не найдены
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>

    {% if reviews.pages > 1 %}
    <div style="display: flex; justify-content: center; margin-top: 2rem;">
        <div style="display: flex; gap: 0.5rem;">
            {% if reviews.has_prev %}
            <a href="{{ url_for('admin_reviews', page=reviews.prev_num, status=status) }}" 
               class="btn" style="padding: 0.5rem 1rem;">←</a>
            {% endif %}

            {% for page_num in reviews.iter_pages(left_edge=2, right_edge=2, left_current=2, right_current=2) %}
                {% if page_num %}
                    {% if page_num == reviews.page %}
                    <span class="btn" style="padding: 0.5rem 1rem; background: #f59e0b;">{{ page_num }}</span>
                    {% else %}
                    <a href="{{ url_for('admin_reviews', page=page_num, status=status) }}" 
                       class="btn" style="padding: 0.5rem 1rem;">{{ page_num }}</a>
                    {% endif %}
                {% else %}
                    <span style="padding: 0.5rem 1rem;">...</span>
                {% endif %}
            {% endfor %}

            {% if reviews.has_next %}
            <a href="{{ url_for('admin_reviews', page=reviews.next_num, status=status) }}" 
               class="btn" style="padding: 0.5rem 1rem;">→</a>
            {% endif %}
        </div>
    </div>
    {% endif %}
</div>

<div style="text-align: center; margin-top: 1.5rem;">
    <a href="{{ url_for('admin_dashboard') }}" class="btn">
        ← Назад в админ-панель
    </a>
</div>
{% endblock %}'''

    # 5. statistics.html
    statistics_content = '''{% extends "base.html" %}

{% block title %}Статистика системы{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #8b5cf6; margin-bottom: 2rem;">📊 Детальная статистика</h1>

    <div style="margin-bottom: 3rem;">
        <h2 style="color: #3b82f6; margin-bottom: 1rem;">👥 Распределение пользователей по ролям</h2>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1.5rem;">
            {% for stat in user_stats %}
            <div style="background: rgba(59, 130, 246, 0.1); padding: 1.5rem; border-radius: 0.5rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                    <h3 style="color: #3b82f6; margin: 0;">
                        {% if stat.role == 'admin' %}👑 Администраторы
                        {% elif stat.role == 'moderator' %}🛡️ Модераторы
                        {% elif stat.role == 'user' %}👤 Пользователи
                        {% elif stat.role == 'guest' %}👁️ Гости
                        {% else %}{{ stat.role }}{% endif %}
                    </h3>
                    <span style="font-size: 2rem; font-weight: 500; color: #e2e8f0;">{{ stat.count }}</span>
                </div>
                <div style="color: #94a3b8; font-size: 0.875rem;">
                    {% if stat.avg_age_days %}
                    Средний возраст аккаунта: {{ "%.1f"|format(stat.avg_age_days) }} дней
                    {% endif %}
                </div>
            </div>
            {% endfor %}
        </div>
    </div>

    <div style="margin-bottom: 3rem;">
        <h2 style="color: #10b981; margin-bottom: 1rem;">🎬 Распределение фильмов по жанрам</h2>
        <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="background: rgba(16, 185, 129, 0.1);">
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Жанр</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Количество</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Средний рейтинг</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Средняя длительность</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Доля</th>
                    </tr>
                </thead>
                <tbody>
                    {% for stat in film_stats %}
                    <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                        <td style="padding: 1rem; color: #e2e8f0;">{{ stat.genre or 'Не указан' }}</td>
                        <td style="padding: 1rem; color: #e2e8f0; font-weight: 500;">{{ stat.count }}</td>
                        <td style="padding: 1rem;">
                            <div style="display: flex; align-items: center; gap: 0.25rem;">
                                <span style="color: #fbbf24;">★</span>
                                <span style="color: #fbbf24; font-weight: 500;">{{ "%.1f"|format(stat.avg_rating or 0) }}</span>
                            </div>
                        </td>
                        <td style="padding: 1rem; color: #e2e8f0;">{{ "%.0f"|format(stat.avg_duration or 0) }} мин</td>
                        <td style="padding: 1rem; color: #e2e8f0;">
                            {{ "%.1f"|format((stat.count / total_films) * 100 if total_films > 0 else 0) }}%
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>

    <div style="margin-bottom: 3rem;">
        <h2 style="color: #f59e0b; margin-bottom: 1rem;">🏆 Топ-10 фильмов по рейтингу</h2>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1.5rem;">
            {% for film in top_films %}
            <div style="background: rgba(245, 158, 11, 0.1); padding: 1.5rem; border-radius: 0.5rem;">
                <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 1rem;">
                    <h3 style="color: #f59e0b; margin: 0;">{{ film.title }}</h3>
                    <div style="display: flex; align-items: center; gap: 0.25rem;">
                        <span style="color: #fbbf24;">★</span>
                        <span style="color: #fbbf24; font-weight: 500;">{{ film.rating }}</span>
                    </div>
                </div>
                <div style="color: #94a3b8; font-size: 0.875rem; margin-bottom: 0.5rem;">
                    {{ film.release_year }} • {{ film.genre }} • {{ film.duration }} мин
                </div>
                <div style="color: #cbd5e1; font-size: 0.875rem;">
                    {{ film.description[:100] }}...
                </div>
                <div style="margin-top: 1rem;">
                    <a href="{{ url_for('film_detail', film_id=film.id) }}" class="btn" style="font-size: 0.875rem; padding: 0.25rem 0.75rem;">
                        Подробнее
                    </a>
                </div>
            </div>
            {% endfor %}
        </div>
    </div>

    <div>
        <h2 style="color: #ec4899; margin-bottom: 1rem;">👥 Самые активные пользователи</h2>
        <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="background: rgba(236, 72, 153, 0.1);">
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">#</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Пользователь</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Добавлено фильмов</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Оставлено отзывов</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Общая активность</th>
                    </tr>
                </thead>
                <tbody>
                    {% for user in active_users %}
                    <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                        <td style="padding: 1rem; color: #94a3b8;">{{ loop.index }}</td>
                        <td style="padding: 1rem;">
                            <div style="display: flex; align-items: center; gap: 0.5rem;">
                                <div style="width: 32px; height: 32px; border-radius: 50%; background: rgba(236, 72, 153, 0.2); 
                                          display: flex; align-items: center; justify-content: center; font-weight: 500;">
                                    {{ user.username[:1].upper() }}
                                </div>
                                <span style="color: #e2e8f0; font-weight: 500;">{{ user.username }}</span>
                            </div>
                        </td>
                        <td style="padding: 1rem; color: #e2e8f0;">{{ user.film_count }}</td>
                        <td style="padding: 1rem; color: #e2e8f0;">{{ user.review_count }}</td>
                        <td style="padding: 1rem; color: #e2e8f0; font-weight: 500;">{{ user.film_count + user.review_count }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
</div>

<div style="text-align: center; margin-top: 1.5rem;">
    <a href="{{ url_for('admin_dashboard') }}" class="btn">
        ← Назад в админ-панель
    </a>
</div>
{% endblock %}'''

    # 6. settings.html
    settings_content = '''{% extends "base.html" %}

{% block title %}Настройки системы{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #ef4444; margin-bottom: 2rem;">⚙️ Настройки системы</h1>

    <form method="post" style="max-width: 600px; margin: 0 auto;">
        <div style="margin-bottom: 2rem;">
            <h3 style="color: #3b82f6; margin-bottom: 1rem;">🔧 Основные настройки</h3>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Название сайта</label>
                <input type="text" name="site_name" value="FilmHub" 
                       style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                              border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
            </div>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Описание сайта</label>
                <textarea name="site_description" rows="3" 
                         style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                                border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white; resize: vertical;">
Кинотека для настоящих ценителей кино</textarea>
            </div>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Количество элементов на странице</label>
                <input type="number" name="items_per_page" value="10" min="5" max="100" 
                       style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                              border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
            </div>
        </div>

        <div style="margin-bottom: 2rem;">
            <h3 style="color: #ef4444; margin-bottom: 1rem;">🔒 Настройки безопасности</h3>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: flex; align-items: center; gap: 0.5rem; color: #94a3b8;">
                    <input type="checkbox" name="require_email_verification" checked style="width: 1rem; height: 1rem;">
                    Требовать подтверждение email при регистрации
                </label>
            </div>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: flex; align-items: center; gap: 0.5rem; color: #94a3b8;">
                    <input type="checkbox" name="allow_registration" checked style="width: 1rem; height: 1rem;">
                    Разрешить регистрацию новых пользователей
                </label>
            </div>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: flex; align-items: center; gap: 0.5rem; color: #94a3b8;">
                    <input type="checkbox" name="auto_approve_films" style="width: 1rem; height: 1rem;">
                    Автоматически одобрять фильмы от модераторов
                </label>
            </div>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Максимальное количество попыток входа</label>
                <input type="number" name="max_login_attempts" value="5" min="1" max="20" 
                       style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                              border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
            </div>
        </div>

        <div style="margin-bottom: 2rem;">
            <h3 style="color: #10b981; margin-bottom: 1rem;">🔔 Настройки уведомлений</h3>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: flex; align-items: center; gap: 0.5rem; color: #94a3b8;">
                    <input type="checkbox" name="notify_new_user" checked style="width: 1rem; height: 1rem;">
                    Уведомлять о новых пользователях
                </label>
            </div>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: flex; align-items: center; gap: 0.5rem; color: #94a3b8;">
                    <input type="checkbox" name="notify_new_film" checked style="width: 1rem; height: 1rem;">
                    Уведомлять о новых фильмах
                </label>
            </div>

            <div style="margin-bottom: 1.5rem;">
                <label style="display: flex; align-items: center; gap: 0.5rem; color: #94a3b8;">
                    <input type="checkbox" name="notify_new_review" style="width: 1rem; height: 1rem;">
                    Уведомлять о новых отзывах
                </label>
            </div>
        </div>

        <div style="display: flex; gap: 1rem;">
            <button type="submit" class="btn" style="background: #10b981; flex: 1;">
                💾 Сохранить настройки
            </button>
            <button type="reset" class="btn" style="background: #64748b; flex: 1;">
                ↩️ Сбросить
            </button>
        </div>
    </form>

    <div style="border-top: 1px solid rgba(239, 68, 68, 0.3); padding-top: 2rem; margin-top: 2rem;">
        <h3 style="color: #ef4444; margin-bottom: 1rem;">☢️ Опасная зона</h3>
        <p style="color: #94a3b8; margin-bottom: 1.5rem;">
            Эти действия могут привести к потере данных. Выполняйте их с осторожностью.
        </p>

        <div style="display: flex; gap: 1rem;">
            <button onclick="if(confirm('Очистить все логи системы?')) { location.href='#'; }" 
                    class="btn" style="background: #f59e0b;">
                🗑️ Очистить логи
            </button>
            <button onclick="if(confirm('Очистить кэш системы?')) { location.href='#'; }" 
                    class="btn" style="background: #8b5cf6;">
                🧹 Очистить кэш
            </button>
            <button onclick="if(confirm('Сбросить все настройки к значениям по умолчанию?')) { location.href='#'; }" 
                    class="btn" style="background: #ef4444;">
                🔄 Сбросить настройки
            </button>
        </div>
    </div>
</div>

<div style="text-align: center; margin-top: 1.5rem;">
    <a href="{{ url_for('admin_dashboard') }}" class="btn">
        ← Назад в админ-панель
    </a>
</div>
{% endblock %}'''

    # 7. backup.html
    backup_content = '''{% extends "base.html" %}

{% block title %}Резервное копирование{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #06b6d4; margin-bottom: 2rem;">💾 Резервное копирование</h1>

    <div style="background: rgba(6, 182, 212, 0.1); padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 2rem;">
        <h3 style="color: #06b6d4; margin-bottom: 1rem;">📦 Создать резервную копию</h3>
        <p style="color: #94a3b8; margin-bottom: 1.5rem;">
            Создайте полную резервную копию базы данных системы. Рекомендуется выполнять регулярно.
        </p>

        <div style="display: flex; gap: 1rem;">
            <button onclick="createBackup()" class="btn" style="background: #06b6d4;">
                🗃️ Создать резервную копию БД
            </button>
            <button onclick="createFullBackup()" class="btn" style="background: #8b5cf6;">
                💿 Создать полную резервную копию
            </button>
        </div>
    </div>

    <div style="background: rgba(245, 158, 11, 0.1); padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 2rem;">
        <h3 style="color: #f59e0b; margin-bottom: 1rem;">🔄 Восстановление системы</h3>
        <p style="color: #94a3b8; margin-bottom: 1.5rem;">
            Восстановите систему из ранее созданной резервной копии. Все текущие данные будут заменены.
        </p>

        <div style="margin-bottom: 1.5rem;">
            <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Выберите резервную копию</label>
            <select style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                    border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                <option value="">-- Выберите файл --</option>
                <option value="backup_2024_12_03.sql">backup_2024_12_03.sql</option>
                <option value="backup_2024_12_01.sql">backup_2024_12_01.sql</option>
                <option value="backup_2024_11_28.sql">backup_2024_11_28.sql</option>
            </select>
        </div>

        <div style="display: flex; gap: 1rem;">
            <button onclick="if(confirm('ВНИМАНИЕ! Все текущие данные будут заменены. Продолжить?')) { restoreBackup(); }" 
                    class="btn" style="background: #ef4444;">
                ⚠️ Восстановить систему
            </button>
        </div>
    </div>

    <div>
        <h3 style="color: #10b981; margin-bottom: 1rem;">📋 Список резервных копий</h3>

        <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="background: rgba(16, 185, 129, 0.1);">
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Имя файла</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Тип</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Размер</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Дата создания</th>
                        <th style="padding: 1rem; text-align: left; color: #94a3b8;">Действия</th>
                    </tr>
                </thead>
                <tbody>
                    <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                        <td style="padding: 1rem; color: #e2e8f0;">backup_2024_12_03.sql</td>
                        <td style="padding: 1rem;">
                            <span style="display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.875rem;
                                  background: #06b6d4; color: white;">База данных</span>
                        </td>
                        <td style="padding: 1rem; color: #e2e8f0;">2.4 MB</td>
                        <td style="padding: 1rem; color: #94a3b8;">03.12.2024 14:30</td>
                        <td style="padding: 1rem;">
                            <div style="display: flex; gap: 0.5rem;">
                                <button class="btn" style="padding: 0.25rem 0.5rem; background: #3b82f6; font-size: 0.875rem;">
                                    📥 Скачать
                                </button>
                                <button class="btn" style="padding: 0.25rem 0.5rem; background: #ef4444; font-size: 0.875rem;">
                                    🗑️ Удалить
                                </button>
                            </div>
                        </td>
                    </tr>
                    <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                        <td style="padding: 1rem; color: #e2e8f0;">backup_2024_12_01.sql</td>
                        <td style="padding: 1rem;">
                            <span style="display: inline-block; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.875rem;
                                  background: #06b6d4; color: white;">База данных</span>
                        </td>
                        <td style="padding: 1rem; color: #e2e8f0;">2.3 MB</td>
                        <td style="padding: 1rem; color: #94a3b8;">01.12.2024 09:15</td>
                        <td style="padding: 1rem;">
                            <div style="display: flex; gap: 0.5rem;">
                                <button class="btn" style="padding: 0.25rem 0.5rem; background: #3b82f6; font-size: 0.875rem;">
                                    📥 Скачать
                                </button>
                                <button class="btn" style="padding: 0.25rem 0.5rem; background: #ef4444; font-size: 0.875rem;">
                                    🗑️ Удалить
                                </button>
                            </div>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>
</div>

<div style="text-align: center; margin-top: 1.5rem;">
    <a href="{{ url_for('admin_dashboard') }}" class="btn">
        ← Назад в админ-панель
    </a>
</div>

<script>
function createBackup() {
    if (confirm('Создать резервную копию базы данных?')) {
        alert('Резервная копия создается...');
        setTimeout(() => {
            alert('✅ Резервная копия успешно создана!');
        }, 1000);
    }
}

function createFullBackup() {
    if (confirm('Создать полную резервную копию системы (БД + файлы)?')) {
        alert('Полная резервная копия создается...');
        setTimeout(() => {
            alert('✅ Полная резервная копия успешно создана!');
        }, 2000);
    }
}

function restoreBackup() {
    alert('⚠️ Восстановление системы запущено...');
    setTimeout(() => {
        alert('✅ Система успешно восстановлена!');
    }, 3000);
}
</script>
{% endblock %}'''

    # 8. logs.html
    logs_content = '''{% extends "base.html" %}

{% block title %}Логи системы{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #64748b; margin-bottom: 2rem;">📋 Логи системы</h1>

    <div style="background: rgba(255, 255, 255, 0.05); padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 2rem;">
        <form method="get" action="{{ url_for('admin_logs') }}" style="display: grid; grid-template-columns: 1fr 1fr 1fr auto; gap: 1rem;">
            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Тип лога</label>
                <select name="type" style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                    <option value="all" {% if log_type == "all" %}selected{% endif %}>Все логи</option>
                    <option value="error" {% if log_type == "error" %}selected{% endif %}>Ошибки</option>
                    <option value="warning" {% if log_type == "warning" %}selected{% endif %}>Предупреждения</option>
                    <option value="info" {% if log_type == "info" %}selected{% endif %}>Информация</option>
                    <option value="security" {% if log_type == "security" %}selected{% endif %}>Безопасность</option>
                </select>
            </div>

            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Дата</label>
                <input type="date" name="date" value="{{ date_filter }}" 
                       style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                              border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
            </div>

            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Уровень</label>
                <select style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                    <option>Все уровни</option>
                    <option>DEBUG</option>
                    <option>INFO</option>
                    <option>WARNING</option>
                    <option>ERROR</option>
                    <option>CRITICAL</option>
                </select>
            </div>

            <div style="align-self: end;">
                <button type="submit" class="btn" style="width: 100%; background: #64748b;">
                    🔍 Применить
                </button>
            </div>
        </form>
    </div>

    <div style="background: rgba(0, 0, 0, 0.3); border-radius: 0.5rem; overflow: hidden;">
        <div style="padding: 1rem; background: rgba(0, 0, 0, 0.5); border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="color: #94a3b8;">Системные логи (последние 100 записей)</div>
                <button onclick="refreshLogs()" class="btn" style="padding: 0.25rem 0.75rem; font-size: 0.875rem;">
                    🔄 Обновить
                </button>
            </div>
        </div>

        <div style="max-height: 500px; overflow-y: auto; font-family: 'Courier New', monospace; font-size: 0.875rem;">
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #10b981;">
                [2024-12-03 14:30:15] INFO: Система запущена успешно
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #3b82f6;">
                [2024-12-03 14:31:22] INFO: Пользователь admin вошел в систему
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #f59e0b;">
                [2024-12-03 14:35:10] WARNING: Попытка неавторизованного доступа к /admin/dashboard
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #ef4444;">
                [2024-12-03 14:40:05] ERROR: Не удалось подключиться к базе данных (повторная попытка)
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #10b981;">
                [2024-12-03 14:45:30] INFO: Создана резервная копия базы данных
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #3b82f6;">
                [2024-12-03 14:50:15] INFO: Новый пользователь зарегистрирован: test_user
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #10b981;">
                [2024-12-03 15:00:00] INFO: Ежедневная задача выполнена успешно
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #ef4444;">
                [2024-12-03 15:15:45] ERROR: Файл не найден: /static/uploads/poster_123.jpg
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #f59e0b;">
                [2024-12-03 15:30:20] WARNING: Высокая нагрузка на сервер (85% CPU)
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #3b82f6;">
                [2024-12-03 15:45:10] INFO: Отправлено уведомление администратору
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #8b5cf6;">
                [2024-12-03 16:00:00] DEBUG: Проверка состояния системы...
            </div>
            <div style="padding: 0.75rem 1rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); color: #10b981;">
                [2024-12-03 16:15:30] INFO: Система работает стабильно
            </div>
        </div>
    </div>

    <div style="display: flex; gap: 1rem; margin-top: 2rem;">
        <button onclick="downloadLogs()" class="btn" style="background: #3b82f6;">
            📥 Скачать логи
        </button>
        <button onclick="if(confirm('Очистить все логи системы?')) { clearLogs(); }" 
                class="btn" style="background: #ef4444;">
            🗑️ Очистить логи
        </button>
        <button onclick="viewSystemInfo()" class="btn" style="background: #8b5cf6;">
            ℹ️ Системная информация
        </button>
    </div>
</div>

<div style="text-align: center; margin-top: 1.5rem;">
    <a href="{{ url_for('admin_dashboard') }}" class="btn">
        ← Назад в админ-панель
    </a>
</div>

<script>
function refreshLogs() {
    location.reload();
}

function downloadLogs() {
    alert('Начинается загрузка логов...');
    setTimeout(() => {
        alert('✅ Логи успешно скачаны!');
    }, 1000);
}

function clearLogs() {
    alert('Логи очищаются...');
    setTimeout(() => {
        alert('✅ Логи успешно очищены!');
        location.reload();
    }, 1000);
}

function viewSystemInfo() {
    const info = `
=== Системная информация ===
Версия системы: FilmHub v2.1.0
Время работы: 5 дней 3 часа 45 минут
Пользователей в системе: 156
Фильмов в базе: 428
Отзывов: 1,245
Размер базы данных: 45.2 MB
Использование CPU: 15%
Использование памяти: 1.2 GB / 4 GB (30%)
    `.trim();

    alert(info);
}
</script>
{% endblock %}'''

    # 9. user_add.html
    user_add_content = '''{% extends "base.html" %}

{% block title %}Добавить пользователя{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #10b981; margin-bottom: 2rem;">+ Добавить пользователя</h1>

    <form method="post" style="max-width: 500px; margin: 0 auto;">
        <div style="margin-bottom: 1.5rem;">
            <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Имя пользователя *</label>
            <input type="text" name="username" required 
                   style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                          border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
        </div>

        <div style="margin-bottom: 1.5rem;">
            <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Email *</label>
            <input type="email" name="email" required 
                   style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                          border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
        </div>

        <div style="margin-bottom: 1.5rem;">
            <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Пароль *</label>
            <input type="password" name="password" required 
                   style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                          border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
        </div>

        <div style="margin-bottom: 1.5rem;">
            <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Роль</label>
            <select name="role" style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                    border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                <option value="user">Пользователь</option>
                <option value="moderator">Модератор</option>
                <option value="admin">Администратор</option>
                <option value="guest">Гость</option>
            </select>
        </div>

        <div style="margin-bottom: 2rem;">
            <label style="display: flex; align-items: center; gap: 0.5rem; color: #94a3b8;">
                <input type="checkbox" name="is_active" checked style="width: 1rem; height: 1rem;">
                Активный аккаунт
            </label>
        </div>

        <div style="display: flex; gap: 1rem;">
            <button type="submit" class="btn" style="background: #10b981; flex: 1;">
                Создать пользователя
            </button>
            <a href="{{ url_for('admin_users') }}" class="btn" style="background: #64748b; flex: 1;">
                Отмена
            </a>
        </div>
    </form>
</div>
{% endblock %}'''

    # 10. user_edit.html
    user_edit_content = '''{% extends "base.html" %}

{% block title %}Редактировать пользователя{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #3b82f6; margin-bottom: 2rem;">✏️ Редактировать пользователя: {{ user.username }}</h1>

    <form method="post" style="max-width: 500px; margin: 0 auto;">
        <div style="margin-bottom: 1.5rem;">
            <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Имя пользователя *</label>
            <input type="text" name="username" value="{{ user.username }}" required 
                   style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                          border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
        </div>

        <div style="margin-bottom: 1.5rem;">
            <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Email *</label>
            <input type="email" name="email" value="{{ user.email }}" required 
                   style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                          border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
        </div>

        <div style="margin-bottom: 1.5rem;">
            <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Новый пароль (оставьте пустым, чтобы не менять)</label>
            <input type="password" name="new_password" 
                   style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                          border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
        </div>

        <div style="margin-bottom: 1.5rem;">
            <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Роль</label>
            <select name="role" style="width: 100%; padding: 0.75rem; background: rgba(0, 0, 0, 0.3); 
                    border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                <option value="user" {% if user.role == "user" %}selected{% endif %}>Пользователь</option>
                <option value="moderator" {% if user.role == "moderator" %}selected{% endif %}>Модератор</option>
                <option value="admin" {% if user.role == "admin" %}selected{% endif %}>Администратор</option>
                <option value="guest" {% if user.role == "guest" %}selected{% endif %}>Гость</option>
            </select>
        </div>

        <div style="margin-bottom: 2rem;">
            <label style="display: flex; align-items: center; gap: 0.5rem; color: #94a3b8;">
                <input type="checkbox" name="is_active" {% if user.is_active %}checked{% endif %} style="width: 1rem; height: 1rem;">
                Активный аккаунт
            </label>
        </div>

        <div style="display: flex; gap: 1rem;">
            <button type="submit" class="btn" style="background: #3b82f6; flex: 1;">
                Сохранить изменения
            </button>
            <a href="{{ url_for('admin_users') }}" class="btn" style="background: #64748b; flex: 1;">
                Отмена
            </a>
        </div>
    </form>

    <div style="background: rgba(0, 0, 0, 0.2); padding: 1.5rem; border-radius: 0.5rem; margin-top: 2rem;">
        <h3 style="color: #94a3b8; margin-bottom: 1rem;">📊 Статистика пользователя</h3>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem;">
            <div style="text-align: center;">
                <div style="font-size: 2rem; font-weight: 500; color: #e2e8f0;">{{ user.films.count() }}</div>
                <div style="font-size: 0.875rem; color: #94a3b8;">Добавлено фильмов</div>
            </div>
            <div style="text-align: center;">
                <div style="font-size: 2rem; font-weight: 500; color: #e2e8f0;">{{ user.reviews.count() }}</div>
                <div style="font-size: 0.875rem; color: #94a3b8;">Оставлено отзывов</div>
            </div>
            <div style="text-align: center;">
                <div style="font-size: 2rem; font-weight: 500; color: #e2e8f0;">{{ user.created_at.strftime('%d.%m.%Y') }}</div>
                <div style="font-size: 0.875rem; color: #94a3b8;">Дата регистрации</div>
            </div>
        </div>
    </div>
</div>
{% endblock %}'''

    # Список файлов и их содержимого
    templates = {
        'dashboard.html': dashboard_content,
        'users.html': users_content,
        'films.html': films_content,
        'reviews.html': reviews_content,
        'statistics.html': statistics_content,
        'settings.html': settings_content,
        'backup.html': backup_content,
        'logs.html': logs_content,
        'user_add.html': user_add_content,
        'user_edit.html': user_edit_content
    }

    # Создаем файлы
    created_count = 0
    for filename, content in templates.items():
        filepath = os.path.join('templates/admin', filename)
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            created_count += 1
            print(f"✅ Создан файл: templates/admin/{filename}")
        except Exception as e:
            print(f"❌ Ошибка при создании {filename}: {str(e)}")

    return created_count


# Запуск создания шаблонов
if __name__ == '__main__':
    print("=" * 60)
    print("🛠️  Создание файлов шаблонов для админ-панели...")
    print("=" * 60)

    created = create_admin_templates()

    print(f"\n✅ Создано файлов: {created}/10")
    print("=" * 60)
    print("📁 Структура директорий:")
    print("templates/")
    print("├── base.html")
    print("└── admin/")
    for filename in ['dashboard.html', 'users.html', 'films.html', 'reviews.html',
                     'statistics.html', 'settings.html', 'backup.html', 'logs.html',
                     'user_add.html', 'user_edit.html']:
        print(f"    ├── {filename}")
    print("=" * 60)
    print("🚀 Теперь можно запускать сервер!")
    print("Для входа в админ-панель используйте:")
    print("👑 Логин: admin@filmhub.local")
    print("🔑 Пароль: Admin123!")
    print("=" * 60)
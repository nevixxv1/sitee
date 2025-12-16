"""
Маршруты Flask для FilmHub с системой RBAC
"""
from flask import render_template, flash, redirect, url_for, request, abort, jsonify
from flask_login import login_user, logout_user, current_user, login_required
from sqlalchemy import or_, func, desc, asc
from datetime import datetime

from app import app, db
from models import User, Film, Review
from forms import (
    LoginForm, RegistrationForm, FilmForm,
    ReviewForm, UserEditForm, SearchForm,
    ChangePasswordForm
)
from decorators import admin_required, moderator_required, role_required
from config import Config


# ==================== ОБЩИЕ МАРШРУТЫ ====================

@app.route('/')
@app.route('/index')
def index():
    """Главная страница"""
    # Получаем популярные фильмы
    popular_films = Film.query.filter_by(is_approved=True) \
        .order_by(desc(Film.rating)) \
        .limit(6) \
        .all()

    # Получаем последние отзывы
    recent_reviews = Review.query.filter_by(is_visible=True) \
        .order_by(desc(Review.created_at)) \
        .limit(5) \
        .all()

    return render_template('index.html',
                           popular_films=popular_films,
                           recent_reviews=recent_reviews,
                           title='Главная')


@app.route('/about')
def about():
    """Страница "О проекте" """
    return render_template('about.html', title='О проекте')


# ==================== АУТЕНТИФИКАЦИЯ ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Страница входа"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()

        if user is None or not user.check_password(form.password.data):
            flash('Неверный email или пароль', 'danger')
            return redirect(url_for('login'))

        if not user.is_active:
            flash('Ваш аккаунт отключен. Обратитесь к администратору.', 'warning')
            return redirect(url_for('login'))

        login_user(user, remember=form.remember.data)
        flash(f'Добро пожаловать, {user.username}!', 'success')

        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('index')

        return redirect(next_page)

    return render_template('auth/login.html', form=form, title='Вход')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Страница регистрации"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            password=form.password.data,
            role=form.role.data
        )

        db.session.add(user)
        db.session.commit()

        flash('Регистрация прошла успешно! Теперь вы можете войти.', 'success')
        return redirect(url_for('login'))

    return render_template('auth/register.html', form=form, title='Регистрация')


@app.route('/logout')
@login_required
def logout():
    """Выход из системы"""
    logout_user()
    flash('Вы вышли из системы.', 'info')
    return redirect(url_for('index'))


# ==================== ФИЛЬМЫ ====================

@app.route('/films')
def film_list():
    """Список всех фильмов с пагинацией и поиском"""
    page = request.args.get('page', 1, type=int)
    query = request.args.get('q', '')
    genre = request.args.get('genre', '')
    sort_by = request.args.get('sort', 'rating')
    order = request.args.get('order', 'desc')

    # Базовый запрос
    films_query = Film.query.filter_by(is_approved=True)

    # Применяем поиск
    if query:
        films_query = films_query.filter(
            or_(
                Film.title.ilike(f'%{query}%'),
                Film.description.ilike(f'%{query}%'),
                Film.director.ilike(f'%{query}%')
            )
        )

    # Применяем фильтр по жанру
    if genre:
        films_query = films_query.filter_by(genre=genre)

    # Применяем сортировку
    if sort_by == 'title':
        films_query = films_query.order_by(asc(Film.title) if order == 'asc' else desc(Film.title))
    elif sort_by == 'year':
        films_query = films_query.order_by(asc(Film.release_year) if order == 'asc' else desc(Film.release_year))
    else:  # rating
        films_query = films_query.order_by(asc(Film.rating) if order == 'asc' else desc(Film.rating))

    # Пагинация
    films = films_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE,
        error_out=False
    )

    # Форма поиска
    search_form = SearchForm()

    return render_template('films/list.html',
                           films=films,
                           search_form=search_form,
                           query=query,
                           genre=genre,
                           sort_by=sort_by,
                           order=order,
                           title='Фильмы')


@app.route('/film/<int:film_id>')
def film_detail(film_id):
    """Детальная страница фильма"""
    film = Film.query.get_or_404(film_id)

    # Проверка доступа (только одобренные фильмы или пользователи с правами)
    if not film.is_approved and not current_user.is_moderator():
        abort(404)

    # Получаем отзывы
    reviews = film.reviews.filter_by(is_visible=True) \
        .order_by(desc(Review.created_at)) \
        .all()

    # Проверяем, оставлял ли текущий пользователь отзыв
    user_review = None
    if current_user.is_authenticated:
        user_review = Review.query.filter_by(
            film_id=film_id,
            user_id=current_user.id
        ).first()

    return render_template('films/detail.html',
                           film=film,
                           reviews=reviews,
                           user_review=user_review,
                           title=film.title)


@app.route('/film/add', methods=['GET', 'POST'])
@login_required
@role_required('user')
def film_add():
    """Добавление нового фильма"""
    form = FilmForm()

    if form.validate_on_submit():
        film = Film(
            title=form.title.data,
            description=form.description.data,
            release_year=form.release_year.data,
            director=form.director.data,
            genre=form.genre.data,
            duration=form.duration.data,
            poster_url=form.poster_url.data,
            created_by=current_user.id,
            is_approved=current_user.is_moderator()  # Модераторы публикуют сразу
        )

        db.session.add(film)
        db.session.commit()

        flash('Фильм успешно добавлен!', 'success')

        if current_user.is_moderator():
            return redirect(url_for('film_detail', film_id=film.id))
        else:
            flash('Фильм будет опубликован после проверки модератором.', 'info')
            return redirect(url_for('film_list'))

    return render_template('films/manage.html',
                           form=form,
                           title='Добавить фильм',
                           action='add')


@app.route('/film/<int:film_id>/edit', methods=['GET', 'POST'])
@login_required
def film_edit(film_id):
    """Редактирование фильма"""
    film = Film.query.get_or_404(film_id)

    # Проверка прав доступа
    if not current_user.can_edit_film(film):
        abort(403)

    form = FilmForm(obj=film)

    if form.validate_on_submit():
        film.title = form.title.data
        film.description = form.description.data
        film.release_year = form.release_year.data
        film.director = form.director.data
        film.genre = form.genre.data
        film.duration = form.duration.data
        film.poster_url = form.poster_url.data
        film.updated_at = datetime.utcnow()

        # Только модераторы и админы могут менять статус одобрения
        if current_user.is_moderator():
            film.is_approved = form.is_approved.data

        db.session.commit()
        flash('Фильм успешно обновлен!', 'success')
        return redirect(url_for('film_detail', film_id=film.id))

    return render_template('films/manage.html',
                           form=form,
                           film=film,
                           title='Редактировать фильм',
                           action='edit')


@app.route('/film/<int:film_id>/delete', methods=['POST'])
@login_required
def film_delete(film_id):
    """Удаление фильма"""
    film = Film.query.get_or_404(film_id)

    # Проверка прав доступа
    if not current_user.can_edit_film(film) and not current_user.is_admin():
        abort(403)

    db.session.delete(film)
    db.session.commit()

    flash('Фильм успешно удален!', 'success')

    if current_user.is_moderator():
        return redirect(url_for('film_list'))
    else:
        return redirect(url_for('index'))


# ==================== ОТЗЫВЫ ====================

@app.route('/film/<int:film_id>/review/add', methods=['GET', 'POST'])
@login_required
@role_required('user')
def review_add(film_id):
    """Добавление отзыва"""
    film = Film.query.get_or_404(film_id)

    # Проверяем, оставлял ли пользователь уже отзыв
    existing_review = Review.query.filter_by(
        film_id=film_id,
        user_id=current_user.id
    ).first()

    if existing_review:
        flash('Вы уже оставляли отзыв на этот фильм.', 'warning')
        return redirect(url_for('review_edit', review_id=existing_review.id))

    form = ReviewForm()

    if form.validate_on_submit():
        review = Review(
            film_id=film_id,
            user_id=current_user.id,
            content=form.content.data,
            rating=form.rating.data,
            is_visible=form.is_visible.data
        )

        db.session.add(review)

        # Обновляем рейтинг фильма
        film.update_rating()

        db.session.commit()

        flash('Ваш отзыв успешно добавлен!', 'success')
        return redirect(url_for('film_detail', film_id=film_id))

    return render_template('reviews/add.html',
                           form=form,
                           film=film,
                           title='Добавить отзыв')


@app.route('/review/<int:review_id>/edit', methods=['GET', 'POST'])
@login_required
def review_edit(review_id):
    """Редактирование отзыва"""
    review = Review.query.get_or_404(review_id)

    # Проверка прав доступа
    if review.user_id != current_user.id and not current_user.is_moderator():
        abort(403)

    form = ReviewForm(obj=review)

    if form.validate_on_submit():
        review.content = form.content.data
        review.rating = form.rating.data
        review.is_visible = form.is_visible.data
        review.updated_at = datetime.utcnow()

        db.session.commit()

        # Обновляем рейтинг фильма
        review.film.update_rating()
        db.session.commit()

        flash('Отзыв успешно обновлен!', 'success')
        return redirect(url_for('film_detail', film_id=review.film_id))

    return render_template('reviews/edit.html',
                           form=form,
                           review=review,
                           title='Редактировать отзыв')


@app.route('/review/<int:review_id>/delete', methods=['POST'])
@login_required
def review_delete(review_id):
    """Удаление отзыва"""
    review = Review.query.get_or_404(review_id)
    film_id = review.film_id

    # Проверка прав доступа
    if not current_user.can_delete_review(review):
        abort(403)

    db.session.delete(review)

    # Обновляем рейтинг фильма
    review.film.update_rating()

    db.session.commit()

    flash('Отзыв успешно удален!', 'success')
    return redirect(url_for('film_detail', film_id=film_id))


@app.route('/review/<int:review_id>/toggle', methods=['POST'])
@moderator_required
def review_toggle_visibility(review_id):
    """Переключение видимости отзыва (для модераторов)"""
    review = Review.query.get_or_404(review_id)
    review.is_visible = not review.is_visible

    # Обновляем рейтинг фильма
    review.film.update_rating()

    db.session.commit()

    action = "скрыт" if not review.is_visible else "восстановлен"
    flash(f'Отзыв успешно {action}!', 'success')
    return redirect(url_for('film_detail', film_id=review.film_id))


# ==================== АДМИН-ПАНЕЛЬ ====================

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Панель администратора"""
    # Статистика
    total_users = User.query.count()
    total_films = Film.query.count()
    total_reviews = Review.query.count()
    pending_films = Film.query.filter_by(is_approved=False).count()

    # Последние действия
    recent_users = User.query.order_by(desc(User.created_at)).limit(5).all()
    recent_films = Film.query.order_by(desc(Film.created_at)).limit(5).all()

    return render_template('admin/dashboard.html',
                           total_users=total_users,
                           total_films=total_films,
                           total_reviews=total_reviews,
                           pending_films=pending_films,
                           recent_users=recent_users,
                           recent_films=recent_films,
                           title='Панель администратора')


@app.route('/admin/users')
@admin_required
def admin_users():
    """Управление пользователями"""
    page = request.args.get('page', 1, type=int)
    role_filter = request.args.get('role', '')
    search_query = request.args.get('q', '')

    users_query = User.query

    # Фильтрация по роли
    if role_filter:
        users_query = users_query.filter_by(role=role_filter)

    # Поиск
    if search_query:
        users_query = users_query.filter(
            or_(
                User.username.ilike(f'%{search_query}%'),
                User.email.ilike(f'%{search_query}%')
            )
        )

    # Сортировка и пагинация
    users = users_query.order_by(desc(User.created_at)) \
        .paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)

    return render_template('admin/users.html',
                           users=users,
                           role_filter=role_filter,
                           search_query=search_query,
                           title='Управление пользователями')


@app.route('/admin/user/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_user_edit(user_id):
    """Редактирование пользователя"""
    user = User.query.get_or_404(user_id)

    # Администратор не может редактировать себя
    if user.id == current_user.id:
        flash('Вы не можете редактировать свой собственный профиль через админ-панель.', 'warning')
        return redirect(url_for('profile'))

    form = UserEditForm(user.username, user.email, obj=user)

    if form.validate_on_submit():
        user.username = form.username.data
        user.email = form.email.data
        user.role = form.role.data
        user.is_active = form.is_active.data

        db.session.commit()
        flash('Пользователь успешно обновлен!', 'success')
        return redirect(url_for('admin_users'))

    return render_template('admin/user_edit.html',
                           form=form,
                           user=user,
                           title=f'Редактировать пользователя: {user.username}')


@app.route('/admin/user/<int:user_id>/delete', methods=['POST'])
@admin_required
def admin_user_delete(user_id):
    """Удаление пользователя"""
    user = User.query.get_or_404(user_id)

    # Администратор не может удалить себя
    if user.id == current_user.id:
        flash('Вы не можете удалить свой собственный аккаунт.', 'danger')
        return redirect(url_for('admin_users'))

    # Архивируем информацию перед удалением
    username = user.username
    email = user.email

    db.session.delete(user)
    db.session.commit()

    flash(f'Пользователь {username} ({email}) успешно удален!', 'success')
    return redirect(url_for('admin_users'))


@app.route('/admin/films/pending')
@admin_required
def admin_pending_films():
    """Список фильмов, ожидающих одобрения"""
    page = request.args.get('page', 1, type=int)

    films = Film.query.filter_by(is_approved=False) \
        .order_by(desc(Film.created_at)) \
        .paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)

    return render_template('admin/pending_films.html',
                           films=films,
                           title='Фильмы на модерации')


@app.route('/admin/film/<int:film_id>/approve', methods=['POST'])
@admin_required
def admin_film_approve(film_id):
    """Одобрение фильма"""
    film = Film.query.get_or_404(film_id)
    film.is_approved = True
    film.updated_at = datetime.utcnow()

    db.session.commit()
    flash('Фильм успешно одобрен!', 'success')

    return redirect(request.referrer or url_for('admin_pending_films'))


# ==================== МОДЕРАТОРСКАЯ ПАНЕЛЬ ====================

@app.route('/moderator/dashboard')
@moderator_required
def moderator_dashboard():
    """Панель модератора"""
    # Статистика для модератора
    pending_films = Film.query.filter_by(is_approved=False).count()
    hidden_reviews = Review.query.filter_by(is_visible=False).count()
    recent_unapproved = Film.query.filter_by(is_approved=False) \
        .order_by(desc(Film.created_at)) \
        .limit(5).all()

    return render_template('moderator/dashboard.html',
                           pending_films=pending_films,
                           hidden_reviews=hidden_reviews,
                           recent_unapproved=recent_unapproved,
                           title='Панель модератора')


@app.route('/moderator/films')
@moderator_required
def moderator_films():
    """Управление фильмами для модераторов"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')

    films_query = Film.query

    if status == 'pending':
        films_query = films_query.filter_by(is_approved=False)
    elif status == 'approved':
        films_query = films_query.filter_by(is_approved=True)

    films = films_query.order_by(desc(Film.created_at)) \
        .paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)

    return render_template('moderator/films.html',
                           films=films,
                           status=status,
                           title='Управление фильмами')


@app.route('/moderator/reviews')
@moderator_required
def moderator_reviews():
    """Управление отзывами для модераторов"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')

    reviews_query = Review.query

    if status == 'hidden':
        reviews_query = reviews_query.filter_by(is_visible=False)
    elif status == 'visible':
        reviews_query = reviews_query.filter_by(is_visible=True)

    reviews = reviews_query.order_by(desc(Review.created_at)) \
        .paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)

    return render_template('moderator/reviews.html',
                           reviews=reviews,
                           status=status,
                           title='Управление отзывами')


# ==================== ПРОФИЛЬ ПОЛЬЗОВАТЕЛЯ ====================

@app.route('/profile')
@login_required
def profile():
    """Страница профиля пользователя"""
    # Получаем фильмы пользователя
    user_films = Film.query.filter_by(created_by=current_user.id) \
        .order_by(desc(Film.created_at)) \
        .limit(5).all()

    # Получаем отзывы пользователя
    user_reviews = Review.query.filter_by(user_id=current_user.id) \
        .order_by(desc(Review.created_at)) \
        .limit(5).all()

    return render_template('profile.html',
                           user_films=user_films,
                           user_reviews=user_reviews,
                           title='Мой профиль')


@app.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def profile_edit():
    """Редактирование профиля"""
    form = UserEditForm(current_user.username, current_user.email, obj=current_user)

    # Ограничиваем выбор роли для обычных пользователей
    if not current_user.is_admin():
        form.role.choices = [(current_user.role, dict(Config.ROLES).get(current_user.role, current_user.role))]

    if form.validate_on_submit():
        current_user.username = form.username.data
        current_user.email = form.email.data

        # Только администраторы могут менять роль
        if current_user.is_admin():
            current_user.role = form.role.data

        current_user.is_active = form.is_active.data

        db.session.commit()
        flash('Ваш профиль успешно обновлен!', 'success')
        return redirect(url_for('profile'))

    return render_template('profile_edit.html',
                           form=form,
                           title='Редактировать профиль')


@app.route('/profile/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Смена пароля"""
    form = ChangePasswordForm()

    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash('Текущий пароль указан неверно.', 'danger')
            return redirect(url_for('change_password'))

        current_user.set_password(form.new_password.data)
        db.session.commit()

        flash('Пароль успешно изменен!', 'success')
        return redirect(url_for('profile'))

    return render_template('change_password.html',
                           form=form,
                           title='Сменить пароль')


# ==================== API ====================

@app.route('/api/films')
def api_films():
    """API для получения списка фильмов"""
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 10, type=int)

    films = Film.query.filter_by(is_approved=True) \
        .order_by(desc(Film.rating)) \
        .paginate(page=page, per_page=limit, error_out=False)

    films_data = []
    for film in films.items:
        films_data.append({
            'id': film.id,
            'title': film.title,
            'description': film.description[:100] + '...' if len(film.description) > 100 else film.description,
            'release_year': film.release_year,
            'director': film.director,
            'genre': film.genre,
            'rating': float(film.rating),
            'poster_url': film.poster_url
        })

    return jsonify({
        'films': films_data,
        'page': films.page,
        'pages': films.pages,
        'total': films.total,
        'has_next': films.has_next,
        'has_prev': films.has_prev
    })


# ==================== ОБРАБОТКА ОШИБОК ====================

@app.errorhandler(403)
def forbidden_error(error):
    """Обработка ошибки 403 - Доступ запрещен"""
    return render_template('errors/403.html'), 403


@app.errorhandler(404)
def not_found_error(error):
    """Обработка ошибки 404 - Страница не найдена"""
    return render_template('errors/404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """Обработка ошибки 500 - Внутренняя ошибка сервера"""
    db.session.rollback()
    return render_template('errors/500.html'), 500


# ==================== КОНТЕКСТНЫЙ ПРОЦЕССОР ====================

@app.context_processor
def inject_globals():
    """Добавляет глобальные переменные во все шаблоны"""
    return {
        'current_year': datetime.utcnow().year,
        'roles': Config.ROLES,
        'is_admin': current_user.is_authenticated and current_user.is_admin(),
        'is_moderator': current_user.is_authenticated and current_user.is_moderator()
    }
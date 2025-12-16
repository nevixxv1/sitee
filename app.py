"""
FilmHub - Полная версия с фильмами и отзывами
"""
import os
from flask import Flask, render_template, flash, redirect, url_for, request, abort, jsonify, Response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, current_user, login_required, \
    AnonymousUserMixin
from sqlalchemy import desc, asc, or_, func, case
from datetime import datetime
import bcrypt
from dotenv import load_dotenv
from functools import wraps
import re
from datetime import datetime, timedelta
import json
import csv
from io import StringIO
from werkzeug.utils import secure_filename

# Загрузка переменных окружения
load_dotenv()

# Создание приложения
app = Flask(__name__, static_folder='static', static_url_path='/static')
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production-12345'
app.config['UPLOAD_FOLDER'] = 'static/uploads/posters'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Конфигурация MySQL
db_user = os.environ.get('DB_USER', 'root')
db_password = os.environ.get('DB_PASSWORD', '')
db_host = os.environ.get('DB_HOST', 'localhost')
db_port = os.environ.get('DB_PORT', '3306')
db_name = os.environ.get('DB_NAME', 'filmhub')

app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_recycle': 280,
    'pool_pre_ping': True,
    'connect_args': {
        'charset': 'utf8mb4',
        'use_unicode': True
    }
}

# Пагинация
ITEMS_PER_PAGE = 10

# Инициализация расширений
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите для доступа к этой странице.'
login_manager.login_message_category = 'warning'

# Флаг для инициализации базы данных
db_initialized = False

# Функции валидации
def is_valid_email(email):
    """Простая проверка email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def is_valid_username(username):
    """Проверка имени пользователя"""
    return 3 <= len(username) <= 80 and all(c.isalnum() or c in '_-' for c in username)

def is_valid_password(password):
    """Проверка пароля"""
    return len(password) >= 8

def is_valid_review_content(content):
    """Проверка текста отзыва"""
    return 10 <= len(content) <= 2000

def is_valid_rating(rating):
    """Проверка рейтинга"""
    try:
        rating_num = float(rating)
        return 1 <= rating_num <= 10
    except:
        return False

def is_valid_film_title(title):
    """Проверка названия фильма"""
    return 1 <= len(title) <= 200

def is_valid_film_year(year):
    """Проверка года выпуска"""
    try:
        year_num = int(year)
        return 1888 <= year_num <= datetime.now().year + 5
    except:
        return False

# Функции для работы с постерами
def save_poster_file(file, film_id):
    """Сохраняет загруженный файл постера"""
    if file and allowed_file(file.filename):
        filename = secure_filename(f"film_{film_id}_{datetime.now().timestamp()}.{file.filename.rsplit('.', 1)[1].lower()}")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return filename
    return None


def get_poster_url(film):
    """Получает URL постера в зависимости от типа"""
    if not film:
        return url_for('static', filename='images/default_poster.jpg')

    if film.poster_type == 'upload' and film.poster_filename:
        try:
            # Проверяем существует ли файл
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], film.poster_filename)
            if os.path.exists(filepath):
                return url_for('static', filename=f'uploads/posters/{film.poster_filename}', _external=True)
        except Exception as e:
            print(f"Ошибка загрузки файла: {e}")
            pass

    if film.poster_url:
        return film.poster_url

    # Дефолтная картинка
    return url_for('static', filename='images/default_poster.jpg', _external=True)

# Модели

class AnonymousUser(AnonymousUserMixin):
    def is_admin(self):
        return False

    def is_moderator(self):
        return False

    def can_edit_film(self, film):
        return False

    def can_delete_review(self, review):
        return False

    def has_review_for_film(self, film_id):
        return False

    def has_favorite_film(self, film_id):
        return False


login_manager.anonymous_user = AnonymousUser

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='user', index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # Связи
    films = db.relationship('Film', backref='author', lazy='dynamic', foreign_keys='Film.created_by')
    reviews = db.relationship('Review', backref='author', lazy='dynamic', foreign_keys='Review.user_id')
    favorite_films = db.relationship('FavoriteFilm', backref='favorited_user', lazy='dynamic',
                                     cascade='all, delete-orphan',
                                     overlaps="favorites")
    def set_password(self, password):
        """Хэширование пароля с использованием bcrypt"""
        self.password_hash = bcrypt.hashpw(
            password.encode('utf-8'),
            bcrypt.gensalt(12)
        ).decode('utf-8')

    def check_password(self, password):
        """Проверка пароля"""
        try:
            return bcrypt.checkpw(
                password.encode('utf-8'),
                self.password_hash.encode('utf-8')
            )
        except:
            return False

    def is_admin(self):
        return self.role == 'admin'

    def is_moderator(self):
        return self.role in ['moderator', 'admin']

    def can_edit_film(self, film):
        """Может ли пользователь редактировать фильм"""
        if self.is_admin():
            return True
        elif self.is_moderator():
            return True
        elif film.created_by == self.id:
            return True
        return False

    def can_delete_review(self, review):
        """Может ли пользователь удалить отзыв"""
        if self.is_admin():
            return True
        elif self.is_moderator():
            return True
        elif review.user_id == self.id:
            return True
        return False

    def has_review_for_film(self, film_id):
        """Проверяет, оставил ли пользователь отзыв на фильм"""
        return Review.query.filter_by(film_id=film_id, user_id=self.id).first() is not None

    def __repr__(self):
        return f'<User {self.username}>'

    def has_favorite_film(self, film_id):
        """Проверяет, есть ли фильм в избранном у пользователя"""
        return FavoriteFilm.query.filter_by(
            user_id=self.id,
            film_id=film_id
        ).first() is not None

    def add_favorite_film(self, film_id):
        """Добавляет фильм в избранное"""
        if not self.has_favorite_film(film_id):
            favorite = FavoriteFilm(user_id=self.id, film_id=film_id)
            db.session.add(favorite)
            db.session.commit()
            return True
        return False

    def remove_favorite_film(self, film_id):
        """Удаляет фильм из избранного"""
        favorite = FavoriteFilm.query.filter_by(
            user_id=self.id,
            film_id=film_id
        ).first()
        if favorite:
            db.session.delete(favorite)
            db.session.commit()
            return True
        return False

    def get_favorite_films(self):
        """Получает все избранные фильмы пользователя"""
        return Film.query.join(FavoriteFilm).filter(
            FavoriteFilm.user_id == self.id
        ).order_by(desc(FavoriteFilm.created_at)).all()


class Film(db.Model):
    __tablename__ = 'film'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text)
    release_year = db.Column(db.Integer, index=True)
    director = db.Column(db.String(200))
    genre = db.Column(db.String(100), index=True)
    duration = db.Column(db.Integer)
    rating = db.Column(db.Numeric(3, 1), default=0.0)

    # Поля для постеров
    poster_url = db.Column(db.String(500))  # для внешних ссылок
    poster_filename = db.Column(db.String(500))  # для загруженных файлов
    poster_type = db.Column(db.String(20), default='url')  # 'url' или 'upload'

    created_by = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    is_approved = db.Column(db.Boolean, default=True)

    # Связи
    reviews = db.relationship('Review', backref='film', lazy='dynamic', cascade='all, delete-orphan')

    def update_rating(self):
        """Обновление рейтинга фильма на основе отзывов"""
        visible_reviews = self.reviews.filter_by(is_visible=True)
        if visible_reviews.count() > 0:
            avg_rating = visible_reviews.with_entities(
                func.avg(Review.rating)
            ).scalar()
            self.rating = round(float(avg_rating or 0), 1)
        else:
            self.rating = 0.0

    def visible_reviews_count(self):
        """Количество видимых отзывов"""
        return self.reviews.filter_by(is_visible=True).count()

    def __repr__(self):
        return f'<Film {self.title}>'

class Review(db.Model):
    __tablename__ = 'review'
    id = db.Column(db.Integer, primary_key=True)
    film_id = db.Column(db.Integer, db.ForeignKey('film.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Numeric(2, 1), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    is_visible = db.Column(db.Boolean, default=True)

    # Уникальный индекс - один пользователь один отзыв на фильм
    __table_args__ = (
        db.UniqueConstraint('film_id', 'user_id', name='unique_film_user'),
    )

    def __repr__(self):
        return f'<Review {self.id} for Film {self.film_id}>'


class FavoriteFilm(db.Model):
    __tablename__ = 'favorite_film'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    film_id = db.Column(db.Integer, db.ForeignKey('film.id', ondelete='CASCADE'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    # Уникальный индекс - один фильм у пользователя может быть только один раз в избранном
    __table_args__ = (
        db.UniqueConstraint('user_id', 'film_id', name='unique_user_film_favorite'),
    )

    # Связи
    film = db.relationship('Film', backref='favorited_by')

    def __repr__(self):
        return f'<FavoriteFilm user:{self.user_id} film:{self.film_id}>'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Декораторы
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
            return redirect(url_for('login'))

        if not current_user.is_admin():
            flash('Только администраторы имеют доступ к этой странице.', 'danger')
            abort(403)

        return f(*args, **kwargs)
    return decorated_function

def moderator_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
            return redirect(url_for('login'))

        if not current_user.is_moderator():
            flash('Только модераторы и администраторы имеют доступ к этой странице.', 'danger')
            abort(403)

        return f(*args, **kwargs)
    return decorated_function

def role_required(role_name):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
                return redirect(url_for('login'))

            roles = {'guest': 0, 'user': 1, 'moderator': 2, 'admin': 3}
            user_role_level = roles.get(current_user.role, 0)
            required_role_level = roles.get(role_name, 0)

            if user_role_level < required_role_level:
                flash('У вас недостаточно прав для доступа к этой странице.', 'danger')
                abort(403)

            return f(*args, **kwargs)
        return decorated_function
    return decorator



# ==================== ОСНОВНЫЕ МАРШРУТЫ ====================

@app.route('/')
def index():
    """Главная страница"""
    # Популярные фильмы (топ 6 по рейтингу)
    popular_films = Film.query.filter_by(is_approved=True) \
        .order_by(desc(Film.rating)) \
        .limit(6) \
        .all()

    # Последние отзывы
    recent_reviews = Review.query.filter_by(is_visible=True) \
        .join(User, Review.user_id == User.id) \
        .add_columns(User.username) \
        .join(Film, Review.film_id == Film.id) \
        .add_columns(Film.title) \
        .order_by(desc(Review.created_at)) \
        .limit(5) \
        .all()

    # Статистика
    stats = {
        'total_films': Film.query.filter_by(is_approved=True).count(),
        'total_users': User.query.count(),
        'total_reviews': Review.query.filter_by(is_visible=True).count(),
        'top_genre': db.session.query(
            Film.genre,
            func.count(Film.id).label('count')
        ).filter_by(is_approved=True) \
            .group_by(Film.genre) \
            .order_by(desc('count')) \
            .first()
    }

    return render_template('index.html',
                           popular_films=popular_films,
                           recent_reviews=recent_reviews,
                           stats=stats)

@app.route('/about')
def about():
    """Страница о проекте"""
    return render_template('about.html')


@app.route('/favorites')
@login_required
def favorites():
    """Страница избранных фильмов"""
    page = request.args.get('page', 1, type=int)

    # Получаем избранные фильмы пользователя
    favorite_films = Film.query.join(FavoriteFilm) \
        .filter(FavoriteFilm.user_id == current_user.id) \
        .order_by(desc(FavoriteFilm.created_at)) \
        .paginate(page=page, per_page=ITEMS_PER_PAGE, error_out=False)

    return render_template('favorites/list.html', films=favorite_films)

# ==================== АУТЕНТИФИКАЦИЯ ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Страница входа"""
    if current_user.is_authenticated:
        flash('Вы уже вошли в систему.', 'info')
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        # Базовая валидация
        if not email:
            flash('Пожалуйста, введите email', 'danger')
            return render_template('auth/login.html')

        if not password:
            flash('Пожалуйста, введите пароль', 'danger')
            return render_template('auth/login.html')

        # Находим пользователя
        user = User.query.filter_by(email=email).first()

        if not user:
            flash('Пользователь с таким email не найден', 'danger')
            return render_template('auth/login.html')

        # Проверяем пароль
        if user.check_password(password):
            login_user(user, remember=False)
            flash(f'Добро пожаловать, {user.username}!', 'success')

            # Перенаправляем на страницу, с которой пришли, или на главную
            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/'):
                next_page = url_for('index')
            return redirect(next_page)
        else:
            flash('Неверный пароль', 'danger')

    return render_template('auth/login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Страница регистрации"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        password2 = request.form.get('password2', '')

        # Валидация
        errors = []

        if not username:
            errors.append('Введите имя пользователя')
        elif not is_valid_username(username):
            errors.append('Имя пользователя должно содержать 3-80 букв, цифр, дефисов или подчеркиваний')
        elif User.query.filter_by(username=username).first():
            errors.append('Это имя пользователя уже занято')

        if not email:
            errors.append('Введите email')
        elif not is_valid_email(email):
            errors.append('Введите корректный email адрес')
        elif User.query.filter_by(email=email).first():
            errors.append('Этот email уже зарегистрирован')

        if not password:
            errors.append('Введите пароль')
        elif not is_valid_password(password):
            errors.append('Пароль должен быть не менее 8 символов')
        elif password != password2:
            errors.append('Пароли не совпадают')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('auth/register.html')

        # Создаем пользователя
        try:
            user = User(username=username, email=email)
            user.set_password(password)

            db.session.add(user)
            db.session.commit()

            flash('Регистрация прошла успешно! Теперь вы можете войти.', 'success')
            return redirect(url_for('login'))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при регистрации: {str(e)}', 'danger')

    return render_template('auth/register.html')

@app.route('/logout')
@login_required
def logout():
    """Выход из системы"""
    username = current_user.username
    logout_user()
    flash(f'Вы вышли из системы, {username}.', 'info')
    return redirect(url_for('index'))


# ==================== ФИЛЬМЫ ====================

@app.route('/films')
def film_list():
    """Список всех фильмов"""
    page = request.args.get('page', 1, type=int)
    query = request.args.get('q', '')
    genre = request.args.get('genre', '')
    sort_by = request.args.get('sort', 'rating')
    order = request.args.get('order', 'desc')

    # Базовый запрос
    films_query = Film.query.filter_by(is_approved=True)

    # Поиск
    if query:
        films_query = films_query.filter(
            or_(
                Film.title.ilike(f'%{query}%'),
                Film.description.ilike(f'%{query}%'),
                Film.director.ilike(f'%{query}%')
            )
        )

    # Фильтр по жанру
    if genre:
        films_query = films_query.filter_by(genre=genre)

    # Сортировка
    if sort_by == 'title':
        films_query = films_query.order_by(asc(Film.title) if order == 'asc' else desc(Film.title))
    elif sort_by == 'year':
        films_query = films_query.order_by(asc(Film.release_year) if order == 'asc' else desc(Film.release_year))
    else:  # rating
        films_query = films_query.order_by(asc(Film.rating) if order == 'asc' else desc(Film.rating))

    # Пагинация
    films = films_query.paginate(
        page=page,
        per_page=ITEMS_PER_PAGE,
        error_out=False
    )

    # Получаем все жанры для фильтра
    genres = db.session.query(Film.genre).filter(Film.genre.isnot(None)).distinct().all()
    genres = [g[0] for g in genres if g[0]]

    return render_template('films/list.html',
                           films=films,
                           query=query,
                           genre=genre,
                           genres=genres,
                           sort_by=sort_by,
                           order=order)

@app.route('/film/<int:film_id>')
def film_detail(film_id):
    """Детальная страница фильма"""
    film = Film.query.get_or_404(film_id)

    # Проверка доступа
    if not film.is_approved and not current_user.is_moderator():
        abort(404)

    # Получаем отзывы
    reviews = Review.query.filter_by(film_id=film_id, is_visible=True) \
        .join(User, Review.user_id == User.id) \
        .add_columns(User.username, User.role) \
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
                           user_review=user_review)


@app.route('/review/<int:review_id>/toggle-visibility', methods=['POST'])
@login_required
def review_toggle_visibility(review_id):
    """Переключение видимости отзыва"""
    review = Review.query.get_or_404(review_id)

    # Проверка прав доступа - только автор или админ
    if current_user.id != review.user_id and not current_user.is_admin:
        flash('У вас нет прав для этого действия', 'danger')
        return redirect(url_for('film_detail', film_id=review.film_id))

    # Переключение видимости
    review.is_visible = not review.is_visible
    db.session.commit()

    flash('Видимость отзыва изменена', 'success')
    return redirect(url_for('film_detail', film_id=review.film_id))

@app.route('/film/add', methods=['GET', 'POST'])
@moderator_required
def film_add():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        release_year = request.form.get('release_year', '')
        director = request.form.get('director', '').strip()
        genre = request.form.get('genre', '').strip()
        duration = request.form.get('duration', '')
        poster_type = request.form.get('poster_type', 'url')
        poster_url = request.form.get('poster_url', '').strip()
        poster_file = request.files.get('poster_file')

        # Валидация
        errors = []

        if not title:
            errors.append('Введите название фильма')
        elif not is_valid_film_title(title):
            errors.append('Название фильма должно быть от 1 до 200 символов')

        if not description:
            errors.append('Введите описание фильма')
        elif len(description) < 10:
            errors.append('Описание должно содержать минимум 10 символов')

        if not release_year:
            errors.append('Введите год выпуска')
        elif not is_valid_film_year(release_year):
            errors.append(f'Год должен быть между 1888 и {datetime.now().year + 5}')

        if not director:
            errors.append('Введите имя режиссера')

        if not genre:
            errors.append('Введите жанр фильма')

        if not duration:
            errors.append('Введите продолжительность фильма')
        else:
            try:
                duration_num = int(duration)
                if duration_num <= 0:
                    errors.append('Продолжительность должна быть положительным числом')
            except:
                errors.append('Продолжительность должна быть числом')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('films/add.html')

        try:
            # Создаем фильм
            film = Film(
                title=title,
                description=description,
                release_year=int(release_year),
                director=director,
                genre=genre,
                duration=int(duration),
                created_by=current_user.id,
                is_approved=True,
                poster_type=poster_type
            )

            # Обработка постера в зависимости от типа
            if poster_type == 'url' and poster_url:
                film.poster_url = poster_url
            elif poster_type == 'upload' and poster_file:
                if poster_file and allowed_file(poster_file.filename):
                    filename = save_poster_file(poster_file, film.id)
                    if filename:
                        film.poster_filename = filename
                else:
                    flash('Некорректный файл постера', 'warning')

            db.session.add(film)
            db.session.flush()  # Получаем ID фильма

            # Если загружаем файл, сохраняем его
            if poster_type == 'upload' and poster_file and not film.poster_filename:
                filename = save_poster_file(poster_file, film.id)
                if filename:
                    film.poster_filename = filename

            db.session.commit()

            flash('Фильм успешно добавлен!', 'success')
            return redirect(url_for('film_detail', film_id=film.id))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при добавлении фильма: {str(e)}', 'danger')

        return render_template('films/add.html')

        @app.route('/film/<int:film_id>/edit', methods=['GET', 'POST'])
        @login_required
        def film_edit(film_id):
            film = Film.query.get_or_404(film_id)

            if not current_user.can_edit_film(film):
                abort(403)

            if request.method == 'POST':
                title = request.form.get('title', '').strip()
                description = request.form.get('description', '').strip()
                release_year = request.form.get('release_year', '')
                director = request.form.get('director', '').strip()
                genre = request.form.get('genre', '').strip()
                duration = request.form.get('duration', '')
                poster_type = request.form.get('poster_type', 'url')
                poster_url = request.form.get('poster_url', '').strip()
                poster_file = request.files.get('poster_file')
                remove_poster = request.form.get('remove_poster') == '1'
        # Валидация
        errors = []

        if not title:
            errors.append('Введите название фильма')
        elif not is_valid_film_title(title):
            errors.append('Название фильма должно быть от 1 до 200 символов')

        if not description:
            errors.append('Введите описание фильма')
        elif len(description) < 10:
            errors.append('Описание должно содержать минимум 10 символов')

        if not release_year:
            errors.append('Введите год выпуска')
        elif not is_valid_film_year(release_year):
            errors.append(f'Год должен быть между 1888 и {datetime.now().year + 5}')

        if not director:
            errors.append('Введите имя режиссера')

        if not genre:
            errors.append('Введите жанр фильма')

        if not duration:
            errors.append('Введите продолжительность фильма')
        else:
            try:
                duration_num = int(duration)
                if duration_num <= 0:
                    errors.append('Продолжительность должна быть положительным числом')
            except:
                errors.append('Продолжительность должна быть числом')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('films/edit.html', film=film)

        try:
            # Обновляем основную информацию
            film.title = title
            film.description = description
            film.release_year = int(release_year)
            film.director = director
            film.genre = genre
            film.duration = int(duration)
            film.updated_at = datetime.now()
            film.poster_type = poster_type

            # Обработка удаления постера
            if remove_poster:
                # Удаляем файл если он существует
                if film.poster_type == 'upload' and film.poster_filename:
                    old_filepath = os.path.join(app.config['UPLOAD_FOLDER'], film.poster_filename)
                    if os.path.exists(old_filepath):
                        os.remove(old_filepath)

                film.poster_url = None
                film.poster_filename = None
            else:
                # Обработка нового постера
                if poster_type == 'url':
                    film.poster_url = poster_url
                    # Удаляем старый файл если был
                    if film.poster_type == 'upload' and film.poster_filename:
                        old_filepath = os.path.join(app.config['UPLOAD_FOLDER'], film.poster_filename)
                        if os.path.exists(old_filepath):
                            os.remove(old_filepath)
                        film.poster_filename = None

                elif poster_type == 'upload' and poster_file:
                    # Удаляем старый файл если был
                    if film.poster_filename:
                        old_filepath = os.path.join(app.config['UPLOAD_FOLDER'], film.poster_filename)
                        if os.path.exists(old_filepath):
                            os.remove(old_filepath)

                    # Сохраняем новый файл
                    if poster_file and allowed_file(poster_file.filename):
                        filename = save_poster_file(poster_file, film.id)
                        if filename:
                            film.poster_filename = filename
                        film.poster_url = None
                    else:
                        flash('Некорректный файл постера', 'warning')

            db.session.commit()
            flash('Фильм успешно обновлен!', 'success')
            return redirect(url_for('film_detail', film_id=film.id))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при обновлении фильма: {str(e)}', 'danger')

        return render_template('films/edit.html', film=film)

@app.route('/film/<int:film_id>/delete', methods=['POST'])
@login_required
def film_delete(film_id):
    """Удаление фильма"""
    film = Film.query.get_or_404(film_id)

    # Проверка прав доступа - только модераторы и админы
    if not current_user.is_moderator():
        abort(403)

    try:
        title = film.title
        db.session.delete(film)
        db.session.commit()

        flash(f'Фильм "{title}" успешно удален!', 'success')

        if current_user.is_moderator():
            return redirect(url_for('film_list'))
        else:
            return redirect(url_for('profile'))

    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при удалении фильма: {str(e)}', 'danger')
        return redirect(url_for('film_detail', film_id=film_id))


@app.route('/film/<int:film_id>/favorite/add', methods=['POST'])
@login_required
def add_favorite_film(film_id):
    """Добавление фильма в избранное"""
    film = Film.query.get_or_404(film_id)

    try:
        if current_user.add_favorite_film(film_id):
            flash(f'Фильм "{film.title}" добавлен в избранное!', 'success')
        else:
            flash('Этот фильм уже в избранном', 'info')

    except Exception as e:
        flash(f'Ошибка при добавлении в избранное: {str(e)}', 'danger')

    return redirect(request.referrer or url_for('film_detail', film_id=film_id))


@app.route('/film/<int:film_id>/favorite/remove', methods=['POST'])
@login_required
def remove_favorite_film(film_id):
    """Удаление фильма из избранного"""
    film = Film.query.get_or_404(film_id)

    try:
        if current_user.remove_favorite_film(film_id):
            flash(f'Фильм "{film.title}" удален из избранного', 'info')
        else:
            flash('Фильм не был в избранном', 'warning')

    except Exception as e:
        flash(f'Ошибка при удалении из избранного: {str(e)}', 'danger')

    return redirect(request.referrer or url_for('film_detail', film_id=film_id))


@app.route('/film/<int:film_id>/favorite/toggle', methods=['POST'])
@login_required
def toggle_favorite_film(film_id):
    """Переключение статуса избранного"""
    film = Film.query.get_or_404(film_id)

    try:
        if current_user.has_favorite_film(film_id):
            current_user.remove_favorite_film(film_id)
            flash(f'Фильм "{film.title}" удален из избранного', 'info')
        else:
            current_user.add_favorite_film(film_id)
            flash(f'Фильм "{film.title}" добавлен в избранное!', 'success')

    except Exception as e:
        flash(f'Ошибка: {str(e)}', 'danger')

    return redirect(request.referrer or url_for('film_detail', film_id=film_id))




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

    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        rating = request.form.get('rating', '')
        is_visible = request.form.get('is_visible', 'on') == 'on'

        # Валидация
        errors = []

        if not content:
            errors.append('Введите текст отзыва')
        elif not is_valid_review_content(content):
            errors.append('Текст отзыва должен быть от 10 до 2000 символов')

        if not rating:
            errors.append('Укажите оценку')
        elif not is_valid_rating(rating):
            errors.append('Оценка должна быть от 1 до 10')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('reviews/add.html', film=film)

        try:
            # Создаем отзыв
            review = Review(
                film_id=film_id,
                user_id=current_user.id,
                content=content,
                rating=float(rating),
                is_visible=is_visible
            )

            db.session.add(review)
            db.session.commit()

            # Обновляем рейтинг фильма
            film.update_rating()
            db.session.commit()

            flash('Ваш отзыв успешно добавлен!', 'success')
            return redirect(url_for('film_detail', film_id=film_id))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при добавлении отзыва: {str(e)}', 'danger')

    return render_template('reviews/add.html', film=film)

@app.route('/reviews/my')
@login_required
def my_reviews():
    """Страница с отзывами текущего пользователя"""
    page = request.args.get('page', 1, type=int)

    reviews = Review.query.filter_by(user_id=current_user.id) \
        .join(Film, Review.film_id == Film.id) \
        .add_columns(Film.title) \
        .order_by(desc(Review.created_at)) \
        .paginate(page=page, per_page=ITEMS_PER_PAGE, error_out=False)

    return render_template('reviews/my.html', reviews=reviews)


@app.route('/review/<int:review_id>/edit', methods=['GET', 'POST'])
@login_required
def review_edit(review_id):
    """Редактирование отзыва"""
    review = Review.query.get_or_404(review_id)

    # Проверка прав доступа
    if review.user_id != current_user.id and not current_user.is_moderator():
        abort(403)

    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        rating = request.form.get('rating', '')
        is_visible = request.form.get('is_visible', 'on') == 'on'

        # Валидация
        errors = []

        if not content:
            errors.append('Введите текст отзыва')
        elif not is_valid_review_content(content):
            errors.append('Текст отзыва должен быть от 10 до 2000 символов')

        if not rating:
            errors.append('Укажите оценку')
        elif not is_valid_rating(rating):
            errors.append('Оценка должна быть от 1 до 10')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('reviews/edit.html', review=review)

        try:
            # Обновляем отзыв
            review.content = content
            review.rating = float(rating)
            review.is_visible = is_visible
            review.updated_at = datetime.now()

            # Обновляем рейтинг фильма
            review.film.update_rating()

            db.session.commit()

            flash('Отзыв успешно обновлен!', 'success')
            return redirect(url_for('film_detail', film_id=review.film_id))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при обновлении отзыва: {str(e)}', 'danger')

    return render_template('reviews/edit.html', review=review)

@app.route('/review/<int:review_id>/delete', methods=['POST'])
@login_required
def review_delete(review_id):
    """Удаление отзыва"""
    review = Review.query.get_or_404(review_id)
    film_id = review.film_id

    # Проверка прав доступа
    if not current_user.can_delete_review(review):
        abort(403)

    try:
        db.session.delete(review)

        # Обновляем рейтинг фильма
        review.film.update_rating()
        db.session.commit()

        flash('Отзыв успешно удален!', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при удалении отзыва: {str(e)}', 'danger')

    # Возвращаем на страницу профиля, если оттуда пришли
    if request.referrer and 'profile' in request.referrer:
        return redirect(url_for('profile'))

    return redirect(url_for('film_detail', film_id=film_id))

# ==================== АДМИН-ПАНЕЛЬ (ПОЛНАЯ ФУНКЦИОНАЛЬНОСТЬ) ====================



@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Панель администратора с полной статистикой"""
    # Базовая статистика
    total_users = User.query.count()
    total_films = Film.query.count()
    total_reviews = Review.query.count()
    pending_films = Film.query.filter_by(is_approved=False).count()
    hidden_reviews = Review.query.filter_by(is_visible=False).count()

    # Активность за сегодня
    today = datetime.now().date()
    today_start = datetime.combine(today, datetime.min.time())

    new_users_today = User.query.filter(User.created_at >= today_start).count()
    today_logins = 0  # В реальном приложении нужно отслеживать логины
    today_films_added = Film.query.filter(Film.created_at >= today_start).count()
    today_reviews_added = Review.query.filter(Review.created_at >= today_start).count()
    today_registrations = new_users_today

    # Последние пользователи и фильмы
    recent_users = User.query.order_by(desc(User.created_at)).limit(10).all()
    recent_films = Film.query.order_by(desc(Film.created_at)).limit(10).all()

    # Статистика за последние 7 дней (для графика)
    last_7_days = datetime.now() - timedelta(days=7)
    total_views = Film.query.with_entities(func.sum(Film.duration)).scalar() or 0

    return render_template('admin/dashboard.html',
                           total_users=total_users,
                           total_films=total_films,
                           total_reviews=total_reviews,
                           pending_films=pending_films,
                           hidden_reviews=hidden_reviews,
                           new_users_today=new_users_today,
                           today_logins=today_logins,
                           today_films_added=today_films_added,
                           today_reviews_added=today_reviews_added,
                           today_registrations=today_registrations,
                           recent_users=recent_users,
                           recent_films=recent_films,
                           total_views=total_views,
                           last_login_time="Сегодня, 12:30"  # Заглушка
                           )


@app.route('/admin/detailed-statistics')
@admin_required
def admin_detailed_statistics():
    """Детальная статистика системы"""
    # Статистика по ролям
    user_stats = db.session.query(
        User.role,
        func.count(User.id).label('count'),
        func.avg(
            func.datediff(func.now(), User.created_at)
        ).label('avg_age_days')
    ).group_by(User.role).all()

    # Статистика по фильмам
    film_stats = db.session.query(
        Film.genre,
        func.count(Film.id).label('count'),
        func.avg(Film.rating).label('avg_rating'),
        func.avg(Film.duration).label('avg_duration')
    ).group_by(Film.genre).all()

    # Топ фильмов по рейтингу
    top_films = Film.query.filter_by(is_approved=True) \
        .order_by(desc(Film.rating)) \
        .limit(10).all()

    # Топ пользователей по активности
    active_users = db.session.query(
        User.username,
        func.count(Film.id).label('film_count'),
        func.count(Review.id).label('review_count')
    ).outerjoin(Film, User.id == Film.created_by) \
        .outerjoin(Review, User.id == Review.user_id) \
        .group_by(User.id) \
        .order_by(desc(func.count(Film.id) + func.count(Review.id))) \
        .limit(10).all()

    # Общая статистика
    total_users = User.query.count()
    total_films = Film.query.count()
    total_reviews = Review.query.count()

    # Средний рейтинг всех фильмов
    avg_film_rating_result = db.session.query(
        func.avg(Film.rating)
    ).filter_by(is_approved=True).scalar()

    avg_film_rating = round(float(avg_film_rating_result or 0), 2)

    # Преобразуем active_users в список для удобства шаблона
    active_users_list = list(enumerate(active_users))

    return render_template('admin/statistics.html',
                           user_stats=user_stats,
                           film_stats=film_stats,
                           top_films=top_films,
                           active_users=active_users_list,
                           total_users=total_users,
                           total_films=total_films,
                           total_reviews=total_reviews,
                           avg_film_rating=avg_film_rating)


@app.route('/admin/users')
@admin_required
def admin_users():
    """Полное управление пользователями"""
    page = request.args.get('page', 1, type=int)
    role_filter = request.args.get('role', '')
    search_query = request.args.get('q', '')
    status_filter = request.args.get('status', '')

    # Базовый запрос
    users_query = User.query

    # Фильтрация по роли
    if role_filter:
        users_query = users_query.filter_by(role=role_filter)

    # Фильтрация по статусу
    if status_filter == 'active':
        users_query = users_query.filter_by(is_active=True)
    elif status_filter == 'inactive':
        users_query = users_query.filter_by(is_active=False)
    elif status_filter == 'banned':
        users_query = users_query.filter_by(is_active=False)

    # Поиск
    if search_query:
        users_query = users_query.filter(
            or_(
                User.username.ilike(f'%{search_query}%'),
                User.email.ilike(f'%{search_query}%')
            )
        )

    # Пагинация
    users = users_query.order_by(desc(User.created_at)) \
        .paginate(page=page, per_page=ITEMS_PER_PAGE, error_out=False)

    # Статистика для быстрых фильтров
    admin_count = User.query.filter_by(role='admin').count()
    moderator_count = User.query.filter_by(role='moderator').count()
    inactive_count = User.query.filter_by(is_active=False).count()

    return render_template('admin/users.html',
                           users=users,
                           role_filter=role_filter,
                           search_query=search_query,
                           status_filter=status_filter,
                           admin_count=admin_count,
                           moderator_count=moderator_count,
                           inactive_count=inactive_count)


@app.route('/admin/user/add', methods=['GET', 'POST'])
@admin_required
def admin_user_add():
    """Добавление нового пользователя администратором"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'user')
        is_active = request.form.get('is_active', 'off') == 'on'

        # Валидация
        errors = []

        if not username:
            errors.append('Введите имя пользователя')
        elif not is_valid_username(username):
            errors.append('Имя пользователя должно содержать 3-80 букв, цифр, дефисов или подчеркиваний')
        elif User.query.filter_by(username=username).first():
            errors.append('Это имя пользователя уже занято')

        if not email:
            errors.append('Введите email')
        elif not is_valid_email(email):
            errors.append('Введите корректный email адрес')
        elif User.query.filter_by(email=email).first():
            errors.append('Этот email уже зарегистрирован')

        if not password:
            errors.append('Введите пароль')
        elif not is_valid_password(password):
            errors.append('Пароль должен быть не менее 8 символов')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('admin/user_add.html')

        try:
            user = User(username=username, email=email, role=role, is_active=is_active)
            user.set_password(password)

            db.session.add(user)
            db.session.commit()

            flash(f'Пользователь {username} успешно создан!', 'success')
            return redirect(url_for('admin_users'))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при создании пользователя: {str(e)}', 'danger')

    return render_template('admin/user_add.html')


@app.route('/admin/user/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_user_edit(user_id):
    """Редактирование пользователя"""
    user = User.query.get_or_404(user_id)

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        role = request.form.get('role', 'user')
        is_active = request.form.get('is_active', 'off') == 'on'
        new_password = request.form.get('new_password', '')

        # Валидация
        errors = []

        if not username:
            errors.append('Введите имя пользователя')
        elif not is_valid_username(username):
            errors.append('Имя пользователя должно содержать 3-80 букв, цифр, дефисов или подчеркиваний')
        elif username != user.username and User.query.filter_by(username=username).first():
            errors.append('Это имя пользователя уже занято')

        if not email:
            errors.append('Введите email')
        elif not is_valid_email(email):
            errors.append('Введите корректный email адрес')
        elif email != user.email and User.query.filter_by(email=email).first():
            errors.append('Этот email уже зарегистрирован')

        if new_password and not is_valid_password(new_password):
            errors.append('Новый пароль должен быть не менее 8 символов')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('admin/user_edit.html', user=user)

        try:
            # Обновляем пользователя
            user.username = username
            user.email = email
            user.role = role
            user.is_active = is_active

            if new_password:
                user.set_password(new_password)

            db.session.commit()

            flash('Пользователь успешно обновлен!', 'success')
            return redirect(url_for('admin_users'))

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при обновлении пользователя: {str(e)}', 'danger')

    return render_template('admin/user_edit.html', user=user)


@app.route('/admin/user/<int:user_id>/toggle-status', methods=['POST'])
@admin_required
def admin_user_toggle_status(user_id):
    """Блокировка/разблокировка пользователя"""
    if user_id == current_user.id:
        flash('Вы не можете изменить свой собственный статус', 'danger')
        return redirect(url_for('admin_users'))

    user = User.query.get_or_404(user_id)

    try:
        user.is_active = not user.is_active
        db.session.commit()

        action = "заблокирован" if not user.is_active else "разблокирован"
        flash(f'Пользователь {user.username} {action}!', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {str(e)}', 'danger')

    return redirect(url_for('admin_users'))


@app.route('/admin/user/<int:user_id>/delete', methods=['POST'])
@admin_required
def admin_user_delete(user_id):
    """Удаление пользователя"""
    if user_id == current_user.id:
        flash('Вы не можете удалить свой собственный аккаунт', 'danger')
        return redirect(url_for('admin_users'))

    user = User.query.get_or_404(user_id)
    username = user.username

    try:
        # Проверяем, есть ли связанные данные
        film_count = Film.query.filter_by(created_by=user.id).count()
        review_count = Review.query.filter_by(user_id=user.id).count()

        if film_count > 0 or review_count > 0:
            flash(f'Нельзя удалить пользователя, у которого есть {film_count} фильмов и {review_count} отзывов',
                  'danger')
            return redirect(url_for('admin_users'))

        db.session.delete(user)
        db.session.commit()

        flash(f'Пользователь {username} удален!', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при удалении: {str(e)}', 'danger')

    return redirect(url_for('admin_users'))


@app.route('/admin/films')
@admin_required
def admin_films():
    """Управление фильмами в админ-панели"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    search_query = request.args.get('q', '')
    genre = request.args.get('genre', '')

    films_query = Film.query

    # Фильтрация по статусу
    if status == 'approved':
        films_query = films_query.filter_by(is_approved=True)
    elif status == 'pending':
        films_query = films_query.filter_by(is_approved=False)

    # Фильтрация по жанру
    if genre:
        films_query = films_query.filter_by(genre=genre)

    # Поиск
    if search_query:
        films_query = films_query.filter(
            or_(
                Film.title.ilike(f'%{search_query}%'),
                Film.description.ilike(f'%{search_query}%'),
                Film.director.ilike(f'%{search_query}%')
            )
        )

    films = films_query.order_by(desc(Film.created_at)) \
        .paginate(page=page, per_page=ITEMS_PER_PAGE, error_out=False)

    # Получаем все жанры для фильтра
    genres = db.session.query(Film.genre).filter(Film.genre.isnot(None)).distinct().all()
    genres = [g[0] for g in genres if g[0]]

    return render_template('admin/films.html',
                           films=films,
                           status=status,
                           search_query=search_query,
                           genre=genre,
                           genres=genres)


@app.route('/admin/reviews')
@admin_required
def admin_reviews():
    """Управление отзывами в админ-панели"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')

    reviews_query = Review.query \
        .join(Film, Review.film_id == Film.id) \
        .add_columns(Film.title) \
        .join(User, Review.user_id == User.id) \
        .add_columns(User.username)

    if status == 'visible':
        reviews_query = reviews_query.filter(Review.is_visible == True)
    elif status == 'hidden':
        reviews_query = reviews_query.filter(Review.is_visible == False)

    reviews = reviews_query.order_by(desc(Review.created_at)) \
        .paginate(page=page, per_page=ITEMS_PER_PAGE, error_out=False)

    return render_template('admin/reviews.html',
                           reviews=reviews,
                           status=status)


@app.route('/admin/statistics')
@admin_required
def admin_statistics():
    """Детальная статистика из базы данных"""
    # Статистика по пользователям
    user_stats = db.session.query(
        User.role,
        func.count(User.id).label('count'),
        func.avg(
            func.datediff(func.now(), User.created_at)
        ).label('avg_age_days')
    ).group_by(User.role).all()

    # Статистика по фильмам (включая все фильмы, не только одобренные)
    film_stats = db.session.query(
        Film.genre,
        func.count(Film.id).label('count'),
        func.avg(Film.rating).label('avg_rating'),
        func.avg(Film.duration).label('avg_duration')
    ).group_by(Film.genre).all()

    # Активность за последние 30 дней
    thirty_days_ago = datetime.now() - timedelta(days=30)

    daily_films = db.session.query(
        func.date(Film.created_at).label('date'),
        func.count(Film.id).label('count')
    ).filter(Film.created_at >= thirty_days_ago) \
        .group_by(func.date(Film.created_at)) \
        .order_by(func.date(Film.created_at)).all()

    daily_reviews = db.session.query(
        func.date(Review.created_at).label('date'),
        func.count(Review.id).label('count')
    ).filter(Review.created_at >= thirty_days_ago) \
        .group_by(func.date(Review.created_at)) \
        .order_by(func.date(Review.created_at)).all()

    # Топ фильмов по рейтингу (только одобренные)
    top_films = Film.query.filter_by(is_approved=True) \
        .order_by(desc(Film.rating)) \
        .limit(10).all()

    # Топ пользователей по активности
    active_users = db.session.query(
        User.username,
        func.count(Film.id).label('film_count'),
        func.count(Review.id).label('review_count')
    ).outerjoin(Film, User.id == Film.created_by) \
        .outerjoin(Review, User.id == Review.user_id) \
        .group_by(User.id) \
        .order_by(desc(func.count(Film.id) + func.count(Review.id))) \
        .limit(10).all()

    # Общая статистика
    total_users = User.query.count()
    total_films_all = Film.query.count()
    total_films_approved = Film.query.filter_by(is_approved=True).count()
    total_reviews = Review.query.count()
    total_reviews_visible = Review.query.filter_by(is_visible=True).count()
    pending_films = Film.query.filter_by(is_approved=False).count()
    hidden_reviews = Review.query.filter_by(is_visible=False).count()

    # Средний рейтинг всех фильмов (только одобренных)
    avg_film_rating_result = db.session.query(
        func.avg(Film.rating)
    ).filter_by(is_approved=True).scalar()

    avg_film_rating = round(float(avg_film_rating_result or 0), 2)

    return render_template('admin/statistics.html',
                           user_stats=user_stats,
                           film_stats=film_stats,
                           daily_films=daily_films,
                           daily_reviews=daily_reviews,
                           top_films=top_films,
                           active_users=active_users,
                           total_users=total_users,
                           total_films=total_films_all,
                           total_films_approved=total_films_approved,
                           total_reviews=total_reviews,
                           total_reviews_visible=total_reviews_visible,
                           pending_films=pending_films,
                           hidden_reviews=hidden_reviews,
                           avg_film_rating=avg_film_rating)
@app.route('/admin/settings')
@admin_required
def admin_settings():
    """Настройки системы"""
    return render_template('admin/settings.html')


@app.route('/admin/backup')
@admin_required
def admin_backup():
    """Резервное копирование"""
    return render_template('admin/backup.html')


@app.route('/admin/logs')
@admin_required
def admin_logs():
    """Просмотр логов"""
    page = request.args.get('page', 1, type=int)
    log_type = request.args.get('type', 'all')
    date_filter = request.args.get('date', '')

    # В реальном приложении здесь была бы работа с лог-файлами или БД
    logs = []

    return render_template('admin/logs.html',
                           logs=logs,
                           log_type=log_type,
                           date_filter=date_filter)


@app.route('/admin/export/users/<format>')
@admin_required
def admin_export_users(format):
    """Экспорт пользователей в CSV или JSON"""
    users = User.query.all()

    if format == 'csv':
        output = StringIO()
        writer = csv.writer(output)

        # Заголовок
        writer.writerow(['ID', 'Username', 'Email', 'Role', 'Status', 'Created At', 'Films Count', 'Reviews Count'])

        # Данные
        for user in users:
            writer.writerow([
                user.id,
                user.username,
                user.email,
                user.role,
                'Active' if user.is_active else 'Inactive',
                user.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                user.films.count(),
                user.reviews.count()
            ])

        output.seek(0)
        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment;filename=users_export.csv"}
        )

    elif format == 'json':
        users_data = []
        for user in users:
            users_data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'is_active': user.is_active,
                'created_at': user.created_at.isoformat(),
                'films_count': user.films.count(),
                'reviews_count': user.reviews.count()
            })

        return jsonify(users_data)

    else:
        flash('Неподдерживаемый формат экспорта', 'danger')
        return redirect(url_for('admin_users'))


# ==================== СОЗДАНИЕ НЕОБХОДИМЫХ ШАБЛОНОВ ====================

def create_admin_templates():
    """Создает необходимые шаблоны для админ-панели"""
    templates_dir = os.path.join('templates', 'admin')
    os.makedirs(templates_dir, exist_ok=True)

    # Список шаблонов и их содержание
    templates = {
        'user_add.html': '''
{% extends "base.html" %}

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
{% endblock %}
''',
        'user_edit.html': '''
{% extends "base.html" %}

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
                <option value="user" {% if user.role == 'user' %}selected{% endif %}>Пользователь</option>
                <option value="moderator" {% if user.role == 'moderator' %}selected{% endif %}>Модератор</option>
                <option value="admin" {% if user.role == 'admin' %}selected{% endif %}>Администратор</option>
                <option value="guest" {% if user.role == 'guest' %}selected{% endif %}>Гость</option>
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

    <!-- Статистика пользователя -->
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
{% endblock %}
'''
    }


def create_all_admin_templates():
    """Создает все необходимые шаблоны для админ-панели"""
    templates_dir = os.path.join('templates', 'admin')
    os.makedirs(templates_dir, exist_ok=True)

    templates = {
        'statistics.html': '''
{% extends "base.html" %}

{% block title %}Статистика системы{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #8b5cf6; margin-bottom: 2rem;">📊 Детальная статистика</h1>

    <!-- Статистика по ролям -->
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
                    {% if stat.avg_age_days is not none %}
                        Средний возраст аккаунта: {{ "%.1f"|format(stat.avg_age_days) }} дней
                    {% endif %}
                </div>
            </div>
            {% endfor %}
        </div>
    </div>

    <!-- Статистика по жанрам -->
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

    <!-- Топ фильмов -->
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

    <!-- Топ пользователей -->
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
                    {% for i, user in active_users %}
                    <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                        <td style="padding: 1rem; color: #94a3b8;">{{ i + 1 }}</td>
                        <td style="padding: 1rem;">
                            <div style="display: flex; align-items: center; gap: 0.5rem;">
                                <div style="width: 32px; height: 32px; border-radius: 50%; background: rgba(236, 72, 153, 0.2); 
                                          display: flex; align-items: center; justify-content: center; font-weight: 500;">
                                    {{ user[0][:1].upper() }}
                                </div>
                                <span style="color: #e2e8f0; font-weight: 500;">{{ user[0] }}</span>
                            </div>
                        </td>
                        <td style="padding: 1rem; color: #e2e8f0;">{{ user[1] }}</td>
                        <td style="padding: 1rem; color: #e2e8f0;">{{ user[2] }}</td>
                        <td style="padding: 1rem; color: #e2e8f0; font-weight: 500;">{{ user[1] + user[2] }}</td>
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
{% endblock %}
''',
        'settings.html': '''
{% extends "base.html" %}

{% block title %}Настройки системы{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #ef4444; margin-bottom: 2rem;">⚙️ Настройки системы</h1>

    <!-- Основные настройки -->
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

        <!-- Настройки безопасности -->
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

        <!-- Настройки уведомлений -->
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

        <!-- Кнопки действий -->
        <div style="display: flex; gap: 1rem;">
            <button type="submit" class="btn" style="background: #10b981; flex: 1;">
                💾 Сохранить настройки
            </button>
            <button type="reset" class="btn" style="background: #64748b; flex: 1;">
                ↩️ Сбросить
            </button>
        </div>
    </form>

    <!-- Опасная зона -->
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
{% endblock %}
''',
        'backup.html': '''
{% extends "base.html" %}

{% block title %}Резервное копирование{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #06b6d4; margin-bottom: 2rem;">💾 Резервное копирование</h1>

    <!-- Создание резервной копии -->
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

    <!-- Восстановление из резервной копии -->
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

    <!-- Список резервных копий -->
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
        // В реальном приложении здесь был бы AJAX запрос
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
{% endblock %}
''',
        'logs.html': '''
{% extends "base.html" %}

{% block title %}Логи системы{% endblock %}

{% block content %}
<div class="card">
    <h1 style="color: #64748b; margin-bottom: 2rem;">📋 Логи системы</h1>

    <!-- Фильтры логов -->
    <div style="background: rgba(255, 255, 255, 0.05); padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 2rem;">
        <form method="get" action="{{ url_for('admin_logs') }}" style="display: grid; grid-template-columns: 1fr 1fr 1fr auto; gap: 1rem;">
            <div>
                <label style="display: block; margin-bottom: 0.5rem; color: #94a3b8;">Тип лога</label>
                <select name="type" style="width: 100%; padding: 0.5rem 1rem; background: rgba(0, 0, 0, 0.3); 
                        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 0.25rem; color: white;">
                    <option value="all" {% if log_type == 'all' %}selected{% endif %}>Все логи</option>
                    <option value="error" {% if log_type == 'error' %}selected{% endif %}>Ошибки</option>
                    <option value="warning" {% if log_type == 'warning' %}selected{% endif %}>Предупреждения</option>
                    <option value="info" {% if log_type == 'info' %}selected{% endif %}>Информация</option>
                    <option value="security" {% if log_type == 'security' %}selected{% endif %}>Безопасность</option>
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

    <!-- Логи -->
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
            <!-- Пример логов -->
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

    <!-- Действия с логами -->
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
    // В реальном приложении здесь был бы AJAX запрос для скачивания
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
{% endblock %}
'''
    }

    # Создаем файлы шаблонов
    for filename, content in templates.items():
        filepath = os.path.join(templates_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

# Вызываем функцию для создания всех шаблонов при запуске

# ==================== МОДЕРАТОРСКАЯ ПАНЕЛЬ ====================

@app.route('/moderator/dashboard')
@moderator_required
def moderator_dashboard():
    """Панель модератора"""
    pending_films = Film.query.filter_by(is_approved=False).count()
    hidden_reviews = Review.query.filter_by(is_visible=False).count()

    recent_unapproved = Film.query.filter_by(is_approved=False) \
        .order_by(desc(Film.created_at)) \
        .limit(5).all()

    recent_hidden_reviews = Review.query.filter_by(is_visible=False) \
        .join(Film, Review.film_id == Film.id) \
        .add_columns(Film.title) \
        .join(User, Review.user_id == User.id) \
        .add_columns(User.username) \
        .order_by(desc(Review.created_at)) \
        .limit(5).all()

    return render_template('moderator/dashboard.html',
                           pending_films=pending_films,
                           hidden_reviews=hidden_reviews,
                           recent_unapproved=recent_unapproved,
                           recent_hidden_reviews=recent_hidden_reviews)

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
        .paginate(page=page, per_page=ITEMS_PER_PAGE, error_out=False)

    return render_template('moderator/films.html',
                           films=films,
                           status=status)

@app.route('/moderator/reviews')
@moderator_required
def moderator_reviews():
    """Управление отзывами для модераторов"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')

    reviews_query = Review.query \
        .join(Film, Review.film_id == Film.id) \
        .add_columns(Film.title) \
        .join(User, Review.user_id == User.id) \
        .add_columns(User.username)

    if status == 'hidden':
        reviews_query = reviews_query.filter(Review.is_visible == False)
    elif status == 'visible':
        reviews_query = reviews_query.filter(Review.is_visible == True)

    reviews = reviews_query.order_by(desc(Review.created_at)) \
        .paginate(page=page, per_page=ITEMS_PER_PAGE, error_out=False)

    return render_template('moderator/reviews.html',
                           reviews=reviews,
                           status=status)

@app.route('/moderator/film/<int:film_id>/approve', methods=['POST'])
@moderator_required
def moderator_film_approve(film_id):
    """Одобрение фильма"""
    film = Film.query.get_or_404(film_id)

    try:
        film.is_approved = True
        film.updated_at = datetime.now()()
        db.session.commit()

        flash('Фильм успешно одобрен!', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {str(e)}', 'danger')

    return redirect(url_for('moderator_films', status='pending'))

@app.route('/moderator/film/<int:film_id>/reject', methods=['POST'])
@moderator_required
def moderator_film_reject(film_id):
    """Отклонение фильма"""
    film = Film.query.get_or_404(film_id)
    title = film.title

    try:
        db.session.delete(film)
        db.session.commit()

        flash(f'Фильм "{title}" отклонен и удален!', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {str(e)}', 'danger')

    return redirect(url_for('moderator_films', status='pending'))

# ==================== ПРОФИЛЬ ====================

@app.route('/profile')
@login_required
def profile():
    """Страница профиля пользователя"""

    # Отзывы пользователя
    user_reviews = Review.query.filter_by(user_id=current_user.id) \
        .join(Film, Review.film_id == Film.id) \
        .add_columns(Film.title) \
        .order_by(desc(Review.created_at)) \
        .limit(5).all()

    user_reviews_total = Review.query.filter_by(user_id=current_user.id).count()

    # Средняя оценка пользователя
    avg_rating_result = db.session.query(
        func.avg(Review.rating)
    ).filter_by(user_id=current_user.id).scalar()

    average_rating = float(avg_rating_result) if avg_rating_result else 0

    # Дней с регистрации
    days_registered = (datetime.now() - current_user.created_at).days

    # Избранные фильмы (первые 4)
    favorite_films = current_user.get_favorite_films()[:4]
    favorite_films_count = len(current_user.get_favorite_films())

    # Обновляем статистику
    return render_template('profile.html',
                           user_reviews=user_reviews,
                           user_reviews_total=user_reviews_total,
                           average_rating=average_rating,
                           days_registered=days_registered,
                           favorite_films=favorite_films,
                           favorite_films_count=favorite_films_count)


# ==================== ПОИСК И API ====================

@app.route('/search')
def search():
    """Поиск фильмов"""
    query = request.args.get('q', '')
    if not query:
        return redirect(url_for('film_list'))

    page = request.args.get('page', 1, type=int)

    films = Film.query.filter(
        or_(
            Film.title.ilike(f'%{query}%'),
            Film.description.ilike(f'%{query}%'),
            Film.director.ilike(f'%{query}%'),
            Film.genre.ilike(f'%{query}%')
        ),
        Film.is_approved == True
    ).order_by(desc(Film.rating)) \
        .paginate(page=page, per_page=ITEMS_PER_PAGE, error_out=False)

    return render_template('films/search.html', films=films, query=query)

@app.route('/api/film/<int:film_id>/rating')
def api_film_rating(film_id):
    """API для получения рейтинга фильма"""
    film = Film.query.get_or_404(film_id)
    return jsonify({
        'rating': float(film.rating),
        'reviews_count': film.visible_reviews_count()
    })

@app.route('/api/search/suggestions')
def api_search_suggestions():
    """API для автодополнения поиска"""
    query = request.args.get('q', '')
    if len(query) < 2:
        return jsonify([])

    films = Film.query.filter(
        Film.title.ilike(f'%{query}%'),
        Film.is_approved == True
    ).limit(10).all()

    suggestions = [{
        'title': film.title,
        'year': film.release_year,
        'url': url_for('film_detail', film_id=film.id)
    } for film in films]

    return jsonify(suggestions)

# ==================== ОБРАБОТЧИКИ ОШИБОК ====================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404

@app.errorhandler(403)
def forbidden_error(error):
    return render_template('errors/403.html'), 403

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('errors/500.html'), 500

@app.context_processor
def inject_globals():
    return {
        'current_year': datetime.now().year,
        'is_admin': current_user.is_authenticated and current_user.is_admin(),
        'is_moderator': current_user.is_authenticated and current_user.is_moderator(),
        'ROLES': {
            'guest': 0,
            'user': 1,
            'moderator': 2,
            'admin': 3
        },
        'enumerate': enumerate,  # Убедитесь, что это есть
        'get_poster_url': get_poster_url,
        'range': range,  # Добавьте тоже на всякий случай
        'len': len
    }


if __name__ == '__main__':
    # Создаем директории для шаблонов
    os.makedirs('templates/admin', exist_ok=True)
    os.makedirs('templates/moderator', exist_ok=True)
    os.makedirs('templates/errors', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    create_admin_templates()
    create_all_admin_templates()

    print("\n" + "=" * 60)
    print("🚀 Запуск FilmHub с полнофункциональной админ-панелью")
    print("=" * 60 + "\n")
    print("👑 Админ-панель доступна по адресу: /admin/dashboard")
    print("👤 Для входа используйте: admin@filmhub.local / Admin123!")
    print("\n" + "=" * 60)

    app.run(debug=True, port=5000)
"""
Формы Flask-WTF для FilmHub
"""
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SelectField, IntegerField, DecimalField, BooleanField, \
    SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError, NumberRange, Optional
from flask_wtf.file import FileField, FileAllowed
from models import User


class LoginForm(FlaskForm):
    """Форма входа"""
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', validators=[DataRequired()])
    remember = BooleanField('Запомнить меня')
    submit = SubmitField('Войти')


class RegistrationForm(FlaskForm):
    """Форма регистрации"""
    username = StringField('Имя пользователя',
                           validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email',
                        validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField('Пароль',
                             validators=[DataRequired(), Length(min=8)])
    password2 = PasswordField('Повторите пароль',
                              validators=[DataRequired(), EqualTo('password')])
    role = SelectField('Роль',
                       choices=[('user', 'Пользователь'), ('guest', 'Гость')],
                       default='user')
    submit = SubmitField('Зарегистрироваться')

    def validate_username(self, username):
        """Проверка уникальности имени пользователя"""
        user = User.query.filter_by(username=username.data).first()
        if user is not None:
            raise ValidationError('Это имя пользователя уже занято.')

    def validate_email(self, email):
        """Проверка уникальности email"""
        user = User.query.filter_by(email=email.data).first()
        if user is not None:
            raise ValidationError('Этот email уже зарегистрирован.')


class FilmForm(FlaskForm):
    """Форма добавления/редактирования фильма"""
    title = StringField('Название', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Описание', validators=[DataRequired()])
    release_year = IntegerField('Год выпуска',
                                validators=[DataRequired(), NumberRange(min=1888, max=2100)])
    director = StringField('Режиссер', validators=[DataRequired(), Length(max=200)])
    genre = StringField('Жанр', validators=[DataRequired(), Length(max=100)])
    duration = IntegerField('Продолжительность (минут)',
                            validators=[DataRequired(), NumberRange(min=1)])
    poster_url = StringField('Ссылка на постер (URL)', validators=[Optional(), Length(max=500)])
    poster_file = FileField('Загрузить постер',
                            validators=[FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Только изображения!')])
    is_approved = BooleanField('Одобрено для публикации', default=True)
    submit = SubmitField('Сохранить')


class ReviewForm(FlaskForm):
    """Форма добавления/редактирования отзыва"""
    content = TextAreaField('Текст отзыва',
                            validators=[DataRequired(), Length(min=10, max=2000)])
    rating = DecimalField('Оценка (1-10)',
                          validators=[DataRequired(), NumberRange(min=1, max=10)],
                          places=1)
    is_visible = BooleanField('Видимый для всех', default=True)
    submit = SubmitField('Опубликовать')


class UserEditForm(FlaskForm):
    """Форма редактирования пользователя (для администраторов)"""
    username = StringField('Имя пользователя',
                           validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email',
                        validators=[DataRequired(), Email(), Length(max=120)])
    role = SelectField('Роль',
                       choices=[
                           ('guest', 'Гость'),
                           ('user', 'Пользователь'),
                           ('moderator', 'Модератор'),
                           ('admin', 'Администратор')
                       ])
    is_active = BooleanField('Активен', default=True)
    submit = SubmitField('Сохранить изменения')

    def __init__(self, original_username, original_email, *args, **kwargs):
        super(UserEditForm, self).__init__(*args, **kwargs)
        self.original_username = original_username
        self.original_email = original_email

    def validate_username(self, username):
        """Проверка уникальности имени пользователя (кроме текущего)"""
        if username.data != self.original_username:
            user = User.query.filter_by(username=username.data).first()
            if user is not None:
                raise ValidationError('Это имя пользователя уже занято.')

    def validate_email(self, email):
        """Проверка уникальности email (кроме текущего)"""
        if email.data != self.original_email:
            user = User.query.filter_by(email=email.data).first()
            if user is not None:
                raise ValidationError('Этот email уже зарегистрирован.')


class SearchForm(FlaskForm):
    """Форма поиска фильмов"""
    query = StringField('Поиск', validators=[DataRequired()])
    genre = SelectField('Жанр', choices=[
        ('', 'Все жанры'),
        ('Драма', 'Драма'),
        ('Комедия', 'Комедия'),
        ('Фантастика', 'Фантастика'),
        ('Боевик', 'Боевик'),
        ('Триллер', 'Триллер'),
        ('Ужасы', 'Ужасы'),
        ('Мелодрама', 'Мелодрама'),
        ('Детектив', 'Детектив'),
        ('Приключения', 'Приключения')
    ])
    min_year = IntegerField('Год от', validators=[Optional(), NumberRange(min=1888, max=2100)])
    max_year = IntegerField('Год до', validators=[Optional(), NumberRange(min=1888, max=2100)])
    submit = SubmitField('Найти')


class ChangePasswordForm(FlaskForm):
    """Форма смены пароля"""
    current_password = PasswordField('Текущий пароль', validators=[DataRequired()])
    new_password = PasswordField('Новый пароль',
                                 validators=[DataRequired(), Length(min=8)])
    new_password2 = PasswordField('Повторите новый пароль',
                                  validators=[DataRequired(), EqualTo('new_password')])
    submit = SubmitField('Сменить пароль')
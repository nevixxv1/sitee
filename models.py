"""
Модели данных для FilmHub с поддержкой MySQL 5.6
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import bcrypt
from config import Config

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='user', index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    def has_role(self, role_name):
        """Проверяет, есть ли у пользователя требуемая роль или выше"""
        return Config.ROLES.get(self.role, 0) >= Config.ROLES.get(role_name, 0)

    def is_admin(self):
        return self.role == 'admin'

    def is_moderator(self):
        return self.role in ['moderator', 'admin']

    def can_edit_film(self, film):
        if self.is_admin():
            return True
        elif self.is_moderator():
            return True
        elif self.role == 'user' and film.created_by == self.id:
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

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class Film(db.Model):
    """
    Модель фильма
    """
    __tablename__ = 'film'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text)
    release_year = db.Column(db.Integer, index=True)
    director = db.Column(db.String(200))
    genre = db.Column(db.String(100), index=True)
    duration = db.Column(db.Integer)  # в минутах
    rating = db.Column(db.Numeric(3, 1), default=0.0)
    poster_url = db.Column(db.String(500))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_approved = db.Column(db.Boolean, default=True)

    # Связи
    reviews = db.relationship('Review', backref='film', lazy='dynamic', cascade='all, delete-orphan')

    def update_rating(self):
        """Обновление рейтинга фильма на основе отзывов"""
        if self.reviews.filter_by(is_visible=True).count() > 0:
            avg_rating = self.reviews.filter_by(is_visible=True).with_entities(
                db.func.avg(Review.rating)
            ).scalar()
            self.rating = round(float(avg_rating or 0), 1)
        else:
            self.rating = 0.0

    def __repr__(self):
        return f'<Film {self.title} ({self.release_year})>'


class Review(db.Model):
    """
    Модель отзыва на фильм
    """
    __tablename__ = 'review'

    id = db.Column(db.Integer, primary_key=True)
    film_id = db.Column(db.Integer, db.ForeignKey('film.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Numeric(2, 1), nullable=False)  # от 1 до 10
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_visible = db.Column(db.Boolean, default=True)

    # Ограничение уникальности - один пользователь один отзыв на фильм
    __table_args__ = (
        db.UniqueConstraint('film_id', 'user_id', name='unique_film_user'),
    )

    def __repr__(self):
        return f'<Review {self.id} for Film {self.film_id} by User {self.user_id}>'
"""
Скрипт инициализации базы данных для FilmHub
Создает таблицы и добавляет тестовые данные
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import User, Film, Review
from datetime import datetime


def create_tables():
    """Создание всех таблиц в базе данных"""
    with app.app_context():
        # Создаем все таблицы
        db.create_all()
        print("✅ Таблицы успешно созданы")


def create_test_data():
    """Создание тестовых данных"""
    with app.app_context():
        # Очищаем таблицы (осторожно!)
        db.session.query(Review).delete()
        db.session.query(Film).delete()
        db.session.query(User).delete()

        # Создаем тестовых пользователей
        users = [
            User(
                username='admin',
                email='admin@filmhub.local',
                password='Admin123!',
                role='admin',
                is_active=True
            ),
            User(
                username='moderator',
                email='moderator@filmhub.local',
                password='Moderator123!',
                role='moderator',
                is_active=True
            ),
            User(
                username='user1',
                email='user@filmhub.local',
                password='User123!',
                role='user',
                is_active=True
            ),
            User(
                username='guest_user',
                email='guest@filmhub.local',
                password='Guest123!',
                role='guest',
                is_active=True
            ),
        ]

        for user in users:
            db.session.add(user)

        db.session.commit()
        print("✅ Тестовые пользователи созданы")

        # Получаем ID пользователей
        admin = User.query.filter_by(username='admin').first()
        moderator = User.query.filter_by(username='moderator').first()
        user1 = User.query.filter_by(username='user1').first()

        # Создаем тестовые фильмы
        films = [
            Film(
                title='Интерстеллар',
                description='Фантастический эпос о путешествии через червоточину в поисках нового дома для человечества.',
                release_year=2014,
                director='Кристофер Нолан',
                genre='Фантастика',
                duration=169,
                rating=8.6,
                poster_url='https://m.media-amazon.com/images/M/MV5BZjdkOTU3MDktN2IxOS00OGEyLWFmMjktY2FiMmZkNWIyODZiXkEyXkFqcGdeQXVyMTMxODk2OTU@._V1_FMjpg_UX1000_.jpg',
                created_by=admin.id,
                is_approved=True
            ),
            Film(
                title='Криминальное чтиво',
                description='Нелинейная история гангстеров, мелких грабителей и боксеров в Лос-Анджелесе.',
                release_year=1994,
                director='Квентин Тарантино',
                genre='Криминал',
                duration=154,
                rating=8.9,
                poster_url='https://m.media-amazon.com/images/M/MV5BNGNhMDIzZTUtNTBlZi00MTRlLWFjM2ItYzViMjE3YzI5MjljXkEyXkFqcGdeQXVyNzkwMjQ5NzM@._V1_FMjpg_UX1000_.jpg',
                created_by=moderator.id,
                is_approved=True
            ),
            Film(
                title='Побег из Шоушенка',
                description='Два заключенных заводят длительную дружбу, находя утешение и искупление через добрые дела.',
                release_year=1994,
                director='Фрэнк Дарабонт',
                genre='Драма',
                duration=142,
                rating=9.3,
                poster_url='https://m.media-amazon.com/images/M/MV5BNDE3ODcxYzMtY2YzZC00NmNlLWJiNDMtZDViZWM2MzIxZDYwXkEyXkFqcGdeQXVyNjAwNDUxODI@._V1_FMjpg_UX1000_.jpg',
                created_by=user1.id,
                is_approved=True
            ),
            Film(
                title='Начало',
                description='Вор, который крадет корпоративные секреты через использование технологии обмена сновидениями.',
                release_year=2010,
                director='Кристофер Нолан',
                genre='Фантастика',
                duration=148,
                rating=8.8,
                poster_url='https://m.media-amazon.com/images/M/MV5BMjAxMzY3NjcxNF5BMl5BanBnXkFtZTcwNTI5OTM0Mw@@._V1_FMjpg_UX1000_.jpg',
                created_by=user1.id,
                is_approved=False  # Ожидает модерации
            ),
        ]

        for film in films:
            db.session.add(film)

        db.session.commit()
        print("✅ Тестовые фильмы созданы")

        # Получаем ID фильмов
        interstellar = Film.query.filter_by(title='Интерстеллар').first()
        pulp_fiction = Film.query.filter_by(title='Криминальное чтиво').first()
        shawshank = Film.query.filter_by(title='Побег из Шоушенка').first()
        inception = Film.query.filter_by(title='Начало').first()

        # Создаем тестовые отзывы
        reviews = [
            Review(
                film_id=interstellar.id,
                user_id=user1.id,
                content='Великолепный фильм с потрясающей научной составляющей! Визуальные эффекты и музыка создают неповторимую атмосферу.',
                rating=9.5,
                is_visible=True
            ),
            Review(
                film_id=interstellar.id,
                user_id=moderator.id,
                content='Визуальные эффекты на высоте, но сюжет немного затянут в середине фильма.',
                rating=8.0,
                is_visible=True
            ),
            Review(
                film_id=pulp_fiction.id,
                user_id=user1.id,
                content='Культовое кино с блестящими диалогами. Каждая сцена - произведение искусства.',
                rating=9.0,
                is_visible=True
            ),
            Review(
                film_id=shawshank.id,
                user_id=admin.id,
                content='Лучший фильм всех времен о силе человеческого духа. Смотрю каждый год и каждый раз нахожу что-то новое.',
                rating=10.0,
                is_visible=True
            ),
            Review(
                film_id=inception.id,
                user_id=moderator.id,
                content='Слишком сложный сюжет, тяжело уследить за всеми слоями реальности.',
                rating=6.5,
                is_visible=False  # Скрытый отзыв
            ),
        ]

        for review in reviews:
            db.session.add(review)
            # Обновляем рейтинг фильма
            review.film.update_rating()

        db.session.commit()
        print("✅ Тестовые отзывы созданы")

        print("\n" + "=" * 50)
        print("ТЕСТОВЫЕ ДАННЫЕ УСПЕШНО СОЗДАНЫ")
        print("=" * 50)
        print("\nДоступные учетные записи:")
        print("-" * 30)
        print("Администратор:")
        print("  Email: admin@filmhub.local")
        print("  Пароль: Admin123!")
        print("\nМодератор:")
        print("  Email: moderator@filmhub.local")
        print("  Пароль: Moderator123!")
        print("\nПользователь:")
        print("  Email: user@filmhub.local")
        print("  Пароль: User123!")
        print("\nГость:")
        print("  Email: guest@filmhub.local")
        print("  Пароль: Guest123!")
        print("\n" + "=" * 50)


if __name__ == '__main__':
    print("Инициализация базы данных FilmHub...")
    print("=" * 50)

    try:
        create_tables()
        create_test_data()

        print("\n✅ База данных успешно инициализирована!")
        print("🚀 Запустите приложение командой: flask run")

    except Exception as e:
        print(f"\n❌ Ошибка при инициализации базы данных: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
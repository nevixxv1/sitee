"""
Скрипт для переинициализации базы данных с правильными паролями
"""
import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from flask import Flask
from app import db, User, Film
import bcrypt

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or 'dev-secret-key'

# Конфигурация MySQL
db_user = os.environ.get('DB_USER', 'root')
db_password = os.environ.get('DB_PASSWORD', 'usbw')
db_host = os.environ.get('DB_HOST', 'localhost')
db_port = os.environ.get('DB_PORT', '3306')
db_name = os.environ.get('DB_NAME', 'filmhub')

app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    print("="*50)
    print("ПЕРЕИНИЦИАЛИЗАЦИЯ БАЗЫ ДАННЫХ FILMHUB")
    print("="*50)

    try:
        # Удаляем все таблицы и создаем заново
        print("\n1. Очистка базы данных...")
        db.drop_all()
        db.create_all()
        print("✅ База данных очищена")

        print("\n2. Создание тестовых пользователей...")

        # Тестовые пользователи с правильными паролями
        users = [
            {
                'username': 'admin',
                'email': 'admin@filmhub.local',
                'role': 'admin',
                'password': 'Admin123!'
            },
            {
                'username': 'moderator',
                'email': 'moderator@filmhub.local',
                'role': 'moderator',
                'password': 'Moderator123!'
            },
            {
                'username': 'user1',
                'email': 'user@filmhub.local',
                'role': 'user',
                'password': 'User123!'
            },
            {
                'username': 'guest_user',
                'email': 'guest@filmhub.local',
                'role': 'guest',
                'password': 'Guest123!'
            }
        ]

        created_users = {}

        for user_data in users:
            user = User(
                username=user_data['username'],
                email=user_data['email'],
                role=user_data['role']
            )

            # Генерируем хеш пароля
            password = user_data['password']
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(12)).decode('utf-8')
            user.password_hash = password_hash

            db.session.add(user)
            created_users[user_data['email']] = user

            print(f"  ✅ {user_data['username']} ({user_data['email']})")
            print(f"     Роль: {user_data['role']}")
            print(f"     Пароль: {password}")
            print(f"     Хеш: {password_hash[:30]}...")

        db.session.commit()

        print("\n3. Создание тестовых фильмов...")

        admin = created_users['admin@filmhub.local']

        films = [
            {
                'title': 'Интерстеллар',
                'description': 'Фантастический эпос о путешествии через червоточину в поисках нового дома для человечества.',
                'release_year': 2014,
                'director': 'Кристофер Нолан',
                'genre': 'Фантастика',
                'duration': 169,
                'rating': 8.6
            },
            {
                'title': 'Криминальное чтиво',
                'description': 'Нелинейная история гангстеров, мелких грабителей и боксеров в Лос-Анджелесе.',
                'release_year': 1994,
                'director': 'Квентин Тарантино',
                'genre': 'Криминал',
                'duration': 154,
                'rating': 8.9
            }
        ]

        for film_data in films:
            film = Film(
                title=film_data['title'],
                description=film_data['description'],
                release_year=film_data['release_year'],
                director=film_data['director'],
                genre=film_data['genre'],
                duration=film_data['duration'],
                rating=film_data['rating'],
                created_by=admin.id
            )
            db.session.add(film)
            print(f"  🎬 {film_data['title']} ({film_data['release_year']})")

        db.session.commit()

        print("\n" + "="*50)
        print("✅ БАЗА ДАННЫХ УСПЕШНО ПЕРЕИНИЦИАЛИЗИРОВАНА!")
        print("\nТЕСТОВЫЕ УЧЕТНЫЕ ЗАПИСИ:")
        print("-" * 40)
        for user_data in users:
            print(f"👤 {user_data['username'].upper()}:")
            print(f"   Email:    {user_data['email']}")
            print(f"   Пароль:   {user_data['password']}")
            print(f"   Роль:     {user_data['role']}")
            print()

        print("📊 СТАТИСТИКА:")
        print(f"   Пользователей: {User.query.count()}")
        print(f"   Фильмов: {Film.query.count()}")
        print("-" * 40)

    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
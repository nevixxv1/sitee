"""
Скрипт для исправления паролей пользователей
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv

load_dotenv()

from flask import Flask
from app import db, User
import bcrypt

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or 'dev-secret-key'

# Конфигурация MySQL
db_user = os.environ.get('DB_USER', 'root')
db_password = os.environ.get('DB_PASSWORD', '')
db_host = os.environ.get('DB_HOST', 'localhost')
db_port = os.environ.get('DB_PORT', '3306')
db_name = os.environ.get('DB_NAME', 'filmhub')

app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    print("=" * 50)
    print("Исправление паролей пользователей")
    print("=" * 50)

    try:
        # Получаем всех пользователей
        users = User.query.all()

        if not users:
            print("❌ Пользователи не найдены")
            sys.exit(1)

        # Пароли для тестовых пользователей
        passwords = {
            'admin@filmhub.local': 'Admin123!',
            'user@filmhub.local': 'User123!',
            'moderator@filmhub.local': 'Moderator123!',
            'guest@filmhub.local': 'Guest123!'
        }

        updated_count = 0

        for user in users:
            if user.email in passwords:
                # Генерируем новый хеш для правильного пароля
                new_password = passwords[user.email]
                new_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt(12)).decode('utf-8')

                print(f"\nПользователь: {user.username} ({user.email})")
                print(f"Старый хеш: {user.password_hash[:30]}...")
                print(f"Новый пароль: {new_password}")
                print(f"Новый хеш: {new_hash[:30]}...")

                # Обновляем пароль
                user.password_hash = new_hash
                updated_count += 1
            else:
                print(f"\n⚠️  Пользователь {user.email} не найден в списке тестовых")
                print("Установите пароль 'password123'")
                new_hash = bcrypt.hashpw('password123'.encode('utf-8'), bcrypt.gensalt(12)).decode('utf-8')
                user.password_hash = new_hash
                updated_count += 1

        # Сохраняем изменения
        db.session.commit()

        print(f"\n" + "=" * 50)
        print(f"✅ Обновлено {updated_count} пользователей")
        print("\nТестовые учетные записи:")
        print("-" * 30)
        print("👑 Администратор:")
        print("  Email: admin@filmhub.local")
        print("  Пароль: Admin123!")
        print("\n🛡️ Модератор:")
        print("  Email: moderator@filmhub.local")
        print("  Пароль: Moderator123!")
        print("\n👤 Пользователь:")
        print("  Email: user@filmhub.local")
        print("  Пароль: User123!")
        print("\n👁️ Гость:")
        print("  Email: guest@filmhub.local")
        print("  Пароль: Guest123!")
        print("\n" + "=" * 50)

    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback

        traceback.print_exc()
        db.session.rollback()
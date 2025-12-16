"""
Декораторы для проверки прав доступа RBAC
"""
from functools import wraps
from flask import flash, redirect, url_for, abort
from flask_login import current_user
from config import Config


def role_required(role_name):
    """
    Декоратор для проверки минимального уровня роли
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
                return redirect(url_for('auth.login'))

            if not current_user.has_role(role_name):
                flash('У вас недостаточно прав для доступа к этой странице.', 'danger')
                abort(403)

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def admin_required(f):
    """
    Декоратор для проверки прав администратора
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
            return redirect(url_for('auth.login'))

        if not current_user.is_admin():
            flash('Только администраторы имеют доступ к этой странице.', 'danger')
            abort(403)

        return f(*args, **kwargs)

    return decorated_function


def moderator_required(f):
    """
    Декоратор для проверки прав модератора или администратора
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
            return redirect(url_for('auth.login'))

        if not current_user.is_moderator():
            flash('Только модераторы и администраторы имеют доступ к этой странице.', 'danger')
            abort(403)

        return f(*args, **kwargs)

    return decorated_function


def permission_required(permission_func, *args):
    """
    Универсальный декоратор для проверки произвольных прав
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*f_args, **f_kwargs):
            if not current_user.is_authenticated:
                flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
                return redirect(url_for('auth.login'))

            if not permission_func(current_user, *args):
                flash('У вас недостаточно прав для выполнения этого действия.', 'danger')
                abort(403)

            return f(*f_args, **f_kwargs)

        return decorated_function

    return decorator
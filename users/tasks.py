from celery import shared_task
from django.utils import timezone
from datetime import timedelta

from .models import User


@shared_task
def deactivate_inactive_users():
    """
    Блокирует пользователей, которые не заходили более 30 дней.
    Обновление выполняется батчем (одним SQL-запросом).
    """
    cutoff = timezone.now() - timedelta(days=30)
    updated = User.objects.filter(
        is_active=True,
        last_login__lt=cutoff,
    ).update(is_active=False)
    return f'Деактивировано пользователей: {updated}'
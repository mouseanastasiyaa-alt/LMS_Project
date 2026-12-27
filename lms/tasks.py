from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

from .models import Subscription, Course


@shared_task
def send_course_update_email(course_id):
    """
    Отправляет письма подписчикам курса об обновлении материалов.
    Если курс обновлялся менее 4 часов назад — письма не отправляются
    (доп. задание).
    """
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return 'Курс не найден'

    # Доп. задание: проверка «курс не обновлялся более 4 часов»
    if course.updated_at and timezone.now() - course.updated_at < timedelta(hours=4):
        return 'Курс обновлялся менее 4 часов назад — письма не отправлены'

    subscriptions = Subscription.objects.filter(course=course).select_related('user')
    emails = [sub.user.email for sub in subscriptions if sub.user.email]

    if not emails:
        return 'Нет подписчиков'

    send_mail(
        subject=f'Обновление курса: {course.title}',
        message=(
            f'Курс «{course.title}» был обновлён. '
            f'Проверьте новые материалы!'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=emails,
        fail_silently=False,
    )
    return f'Письма отправлены: {len(emails)}'
from urllib.parse import urlparse
from rest_framework import serializers


def validate_youtube_link(value):
    """
    Валидатор для поля video_link: разрешает только ссылки на youtube.com
    (включая www.youtube.com, m.youtube.com, youtu.be).
    Пустое значение допускается (поле необязательное).
    """
    if not value:
        return value

    parsed = urlparse(value)
    host = (parsed.netloc or '').lower().split(':')[0]

    allowed_hosts = {
        'youtube.com',
        'www.youtube.com',
        'm.youtube.com',
        'youtu.be',
        'www.youtu.be',
    }

    if host not in allowed_hosts:
        raise serializers.ValidationError(
            'Ссылка должна вести только на youtube.com. '
            'Ссылки на сторонние ресурсы запрещены.'
        )

    return value
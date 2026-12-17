from rest_framework import permissions

class IsModerator(permissions.BasePermission):
    """
    Разрешает доступ только пользователям из группы 'Moderators'.
    Модератор может просматривать и редактировать любые курсы и уроки,
    но не может их создавать или удалять (это контролируется правами Django).
    """
    def has_permission(self, request, view):
        return request.user.groups.filter(name='Moderators').exists()
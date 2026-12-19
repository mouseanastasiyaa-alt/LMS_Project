from rest_framework import permissions


class IsModerator(permissions.BasePermission):
    """
    Разрешает доступ только пользователям из группы 'Moderators'.
    Модератор может просматривать и редактировать любые курсы и уроки,
    но не может их создавать или удалять (это контролируется во views).
    """
    def has_permission(self, request, view):
        return request.user.groups.filter(name='Moderators').exists()


class IsOwner(permissions.BasePermission):
    """
    Разрешает доступ только владельцу объекта (obj.owner == request.user).
    Для объектов без владельца доступ запрещён.
    """
    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user


class IsOwnerOrModerator(permissions.BasePermission):
    """
    Доступ разрешён владельцу объекта ИЛИ модератору.
    """
    def has_object_permission(self, request, view, obj):
        return (
            request.user.groups.filter(name='Moderators').exists()
            or obj.owner == request.user
        )

class IsSelfOrReadOnly(permissions.BasePermission):
    """
    Просмотр любого профиля — можно.
    Редактирование/удаление — только свой профиль (obj == request.user).
    """
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj == request.user

class IsNotModerator(permissions.BasePermission):
    """
    Разрешает доступ только пользователям, НЕ входящим в группу 'Moderators'.
    """
    def has_permission(self, request, view):
        return not request.user.groups.filter(name='Moderators').exists()
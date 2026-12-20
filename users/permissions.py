from rest_framework import permissions


class IsModerator(permissions.BasePermission):
    """
    Разрешает доступ только пользователям из группы 'Moderators'.
    """
    def has_permission(self, request, view):
        return request.user.groups.filter(name='Moderators').exists()


class IsOwner(permissions.BasePermission):
    """
    Разрешает доступ только владельцу объекта (obj.owner == request.user).
    """
    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user


class IsSelfOrReadOnly(permissions.BasePermission):
    """
    Просмотр любого профиля — можно.
    Редактирование/удаление — только свой профиль (obj == request.user).
    """
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj == request.user
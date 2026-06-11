from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """
    Разрешить доступ к объекту только его владельцу.
    Используется совместно с IsAuthenticated.
    """
    message = 'У вас нет прав для доступа к этому объекту.'

    def has_object_permission(self, request, view, obj):
        # obj.owner — поле ForeignKey(User) в модели Transaction
        return obj.owner == request.user

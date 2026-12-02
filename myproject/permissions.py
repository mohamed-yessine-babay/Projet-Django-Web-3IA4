from rest_framework import permissions


class IsChargeur(permissions.BasePermission):
    """Autorise uniquement les utilisateurs dont le rôle est « chargeur »."""

    message = "Réservé aux chargeurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 'chargeur'
        )


class IsTransporteur(permissions.BasePermission):
    """Autorise uniquement les utilisateurs dont le rôle est « transporteur »."""

    message = "Réservé aux transporteurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 'transporteur'
        )


class IsOwnerEntrepriseOrAdmin(permissions.BasePermission):
    """Accès à un objet réservé à l'entreprise propriétaire (ou à un admin)."""

    message = "Vous n'êtes pas propriétaire de cette ressource."

    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.role == 'Admin':
            return True
        user_entreprise = getattr(request.user, 'entreprise', None)
        if user_entreprise is None:
            return False
        owner_field = getattr(view, 'owner_field', 'entreprise')
        return getattr(obj, owner_field, None) == user_entreprise

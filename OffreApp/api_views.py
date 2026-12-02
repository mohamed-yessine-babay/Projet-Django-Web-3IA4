from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from myproject.permissions import IsOwnerEntrepriseOrAdmin, IsTransporteur

from .models import Offre
from .serializers import OffreSerializer


class OffreViewSet(viewsets.ModelViewSet):
    queryset = Offre.objects.select_related(
        "expedition",
        "vehicule",
        "transporteur",
    )
    serializer_class = OffreSerializer
    owner_field = "transporteur"

    def get_queryset(self):
        user = self.request.user
        queryset = Offre.objects.select_related(
            "expedition",
            "vehicule",
            "transporteur",
        ).order_by("-created_at")
        if user.role == "Admin":
            return queryset
        entreprise = getattr(user, "entreprise", None)
        if entreprise is None:
            return queryset.none()
        if user.role == "transporteur":
            return queryset.filter(transporteur=entreprise)
        if user.role == "chargeur":
            return queryset.filter(expedition__entreprise=entreprise)
        return queryset.none()

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), IsTransporteur()]
        if self.action in ("update", "partial_update", "destroy"):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        entreprise = getattr(self.request.user, "entreprise", None)
        if entreprise is None:
            raise ValidationError({"transporteur": "Aucune entreprise associée à cet utilisateur."})
        serializer.save(transporteur=entreprise)
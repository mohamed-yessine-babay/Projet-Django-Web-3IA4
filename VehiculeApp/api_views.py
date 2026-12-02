from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from myproject.permissions import IsOwnerEntrepriseOrAdmin, IsTransporteur

from .models import Vehicule
from .serializers import VehiculeSerializer


class VehiculeViewSet(viewsets.ModelViewSet):
    queryset = Vehicule.objects.all()
    serializer_class = VehiculeSerializer

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), IsTransporteur()]
        if self.action in ("update", "partial_update", "destroy"):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        entreprise = getattr(self.request.user, "entreprise", None)
        if entreprise is None:
            raise ValidationError({"entreprise": "Aucune entreprise associée à cet utilisateur."})
        serializer.save(entreprise=entreprise)
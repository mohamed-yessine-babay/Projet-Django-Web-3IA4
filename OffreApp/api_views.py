from rest_framework import viewsets

from .models import Offre
from .serializers import OffreSerializer


class OffreViewSet(viewsets.ModelViewSet):
    queryset = Offre.objects.select_related(
        "expedition",
        "vehicule",
        "transporteur",
    )
    serializer_class = OffreSerializer
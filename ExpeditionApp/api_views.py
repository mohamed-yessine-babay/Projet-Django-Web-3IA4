from rest_framework import viewsets
from .serializers import ExpeditionSerializer
from .models import Expedition

from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from myproject.permissions import IsChargeur, IsOwnerEntrepriseOrAdmin
from OffreApp.serializers import OffreSerializer

from .models import Expedition
from .serializers import ExpeditionSerializer


class ExpeditionList(APIView):
    def get(self, request):
        expeditions = Expedition.objects.all()
        serializer = ExpeditionSerializer(expeditions, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ExpeditionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ExpeditionDetail(APIView):
    def get_object(self, pk):
        return get_object_or_404(Expedition, pk=pk)

    def get(self, request, pk):
        expedition = self.get_object(pk)
        serializer = ExpeditionSerializer(expedition)
        return Response(serializer.data)

    def put(self, request, pk):
        expedition = self.get_object(pk)
        serializer = ExpeditionSerializer(expedition, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        expedition = self.get_object(pk)
        serializer = ExpeditionSerializer(
            expedition,
            data=request.data,
            partial=True,
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        expedition = self.get_object(pk)
        expedition.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ExpeditionViewSet(viewsets.ModelViewSet):
  queryset = Expedition.objects.all()
  serializer_class = ExpeditionSerializer

  def get_permissions(self):
    if self.action == 'create':
      return [IsAuthenticated(), IsChargeur()]
    if self.action in ('update', 'partial_update', 'destroy', 'offres'):
      return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
    return [IsAuthenticated()]

  def perform_create(self, serializer):
    entreprise = getattr(self.request.user, 'entreprise', None)
    if entreprise is None:
      raise ValidationError({"entreprise": "Aucune entreprise associée à cet utilisateur."})
    serializer.save(entreprise=entreprise)

  @action(detail=True, methods=['get'])
  def offres(self, request, pk=None):
    expedition = self.get_object()
    serializer = OffreSerializer(
      expedition.offres.select_related('expedition', 'vehicule', 'transporteur'),
      many=True,
    )
    return Response(serializer.data)
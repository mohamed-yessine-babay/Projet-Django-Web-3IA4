from rest_framework import serializers

from .models import Entreprise


class EntrepriseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Entreprise
        fields = "__all__"
        read_only_fields = ("created_at", "updated_at")
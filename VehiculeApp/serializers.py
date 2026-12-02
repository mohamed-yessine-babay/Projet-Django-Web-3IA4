from copy import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Vehicule


class VehiculeSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        instance = copy(self.instance) if self.instance else Vehicule()
        for attr, value in attrs.items():
            setattr(instance, attr, value)
        try:
            instance.clean()
        except DjangoValidationError as exc:
            errors = exc.message_dict if hasattr(exc, "error_dict") else exc.messages
            raise serializers.ValidationError(errors)
        return attrs

    class Meta:
        model = Vehicule
        fields = "__all__"
        read_only_fields = ("entreprise", "created_at", "updated_at")
from copy import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Offre


class OffreSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        instance = copy(self.instance) if self.instance else Offre()
        for attr, value in attrs.items():
            setattr(instance, attr, value)
        try:
            instance.clean()
        except DjangoValidationError as exc:
            errors = exc.message_dict if hasattr(exc, "error_dict") else exc.messages
            raise serializers.ValidationError(errors)
        return attrs

    class Meta:
        model = Offre
        fields = "__all__"
        read_only_fields = ("date_proposition", "created_at", "updated_at")
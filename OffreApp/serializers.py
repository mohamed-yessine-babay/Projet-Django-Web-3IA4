from copy import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Offre


class OffreSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        request = self.context.get("request")
        instance = copy(self.instance) if self.instance else Offre()
        for attr, value in attrs.items():
            setattr(instance, attr, value)

        if self.instance is None and request and request.user and request.user.is_authenticated:
            user_entreprise = getattr(request.user, "entreprise", None)
            if user_entreprise is not None:
                instance.transporteur = user_entreprise

        vehicule = attrs.get("vehicule", getattr(self.instance, "vehicule", None))
        if (
            request
            and request.user
            and request.user.is_authenticated
            and request.user.role != "Admin"
            and vehicule is not None
        ):
            user_entreprise = getattr(request.user, "entreprise", None)
            if user_entreprise is None or vehicule.entreprise_id != user_entreprise.pk:
                raise serializers.ValidationError({
                    "vehicule": "Le véhicule doit appartenir à votre entreprise de transport."
                })

        try:
            instance.clean()
        except DjangoValidationError as exc:
            errors = exc.message_dict if hasattr(exc, "error_dict") else exc.messages
            raise serializers.ValidationError(errors)
        return attrs

    class Meta:
        model = Offre
        fields = "__all__"
        read_only_fields = ("date_proposition", "transporteur", "created_at", "updated_at")
from copy import copy
from datetime import date

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Expedition


class ExpeditionSerializer(serializers.ModelSerializer):
  def validate_date_souhaite(self, value):
    if value < date.today():
      raise serializers.ValidationError(
        "La date souhaitée ne peut pas être antérieure à aujourd'hui."
      )
    return value

  def validate(self, attrs):
    ville_depart = attrs.get(
      'ville_depart',
      self.instance.ville_depart if self.instance else None,
    )
    ville_arrive = attrs.get(
      'ville_arrive',
      self.instance.ville_arrive if self.instance else None,
    )
    if (
      ville_depart is not None
      and ville_arrive is not None
      and ville_depart.strip().casefold() == ville_arrive.strip().casefold()
    ):
      raise serializers.ValidationError({
        'ville_arrive': "La ville d'arrivée doit être différente de la ville de départ."
      })

    instance = copy(self.instance) if self.instance else Expedition()
    for attr, value in attrs.items():
      setattr(instance, attr, value)
    try:
      instance.clean()
    except DjangoValidationError as exc:
      errors = exc.message_dict if hasattr(exc, 'error_dict') else exc.messages
      raise serializers.ValidationError(errors)
    return attrs

  class Meta:
    model=Expedition
    fields='__all__'
    read_only_fields = ('reference', 'entreprise', 'created_at', 'updated_at')
    extra_kwargs = {
      'poids_kg': {
        'error_messages': {
          'min_value': 'Le poids doit être positif.',
        },
      },
    }
    
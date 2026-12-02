from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from EntrepriseApp.models import Entreprise, Utilisateur
from ExpeditionApp.models import Expedition
from OffreApp.models import CAPACITE_INDICATIVE, Offre
from VehiculeApp.models import Vehicule


DESTINATIONS = ("Sfax", "Tunis", "Sousse", "Bizerte", "Gabès", "Nabeul")


class Command(BaseCommand):
    help = "Add missing Jalon 2 sample data without changing existing records."

    @transaction.atomic
    def handle(self, *args, **options):
        self._ensure_enterprises("chargeur", 2)
        self._ensure_enterprises("transporteur", 2)
        self._ensure_vehicles(3)
        self._ensure_expeditions()
        self._ensure_offers(4)
        self._report_final_data()

    def _ensure_enterprises(self, kind, target):
        while Entreprise.objects.filter(type_entreprise=kind).count() < target:
            index = 1
            while True:
                username = f"jalon2_{kind}_{index}"
                email = f"jalon2.{kind}.{index}@gmail.com"
                matricule = f"{index:07d}/A/B/M{index:03d}"
                if (
                    not Utilisateur.objects.filter(username=username).exists()
                    and not Utilisateur.objects.filter(email=email).exists()
                    and not Entreprise.objects.filter(matricule_fiscal=matricule).exists()
                ):
                    break
                index += 1

            gerant = Utilisateur.objects.create_user(
                username=username,
                email=email,
                first_name=f"Jalon2 {kind}",
                last_name=str(index),
                role=kind,
            )
            Entreprise.objects.create(
                raison_sociale=f"Jalon 2 {kind} {index}",
                matricule_fiscal=matricule,
                type_entreprise=kind,
                adress="Adresse de test, Tunis, Tunisie",
                gerant=gerant,
            )

    def _ensure_vehicles(self, target):
        transporteurs = list(
            Entreprise.objects.filter(type_entreprise="transporteur").order_by("pk")
        )
        while Vehicule.objects.count() < target:
            entreprise = min(
                transporteurs,
                key=lambda item: Vehicule.objects.filter(entreprise=item).count(),
            )
            index = Vehicule.objects.count() + 1
            immatriculation = f"J2-VEH-{index:03d}"
            while Vehicule.objects.filter(immatriculation=immatriculation).exists():
                index += 1
                immatriculation = f"J2-VEH-{index:03d}"
            Vehicule.objects.create(
                immatriculation=immatriculation,
                type_vehicule="camionnette",
                capacite_kg=1500,
                disponible=True,
                entreprise=entreprise,
            )

    def _ensure_expeditions(self):
        chargeurs = list(
            Entreprise.objects.filter(type_entreprise="chargeur").order_by("pk")
        )
        if not chargeurs:
            raise CommandError("No chargeur enterprise is available for expeditions.")

        for index, city in enumerate(DESTINATIONS):
            if Expedition.objects.filter(ville_arrive__iexact=city).exists():
                continue
            Expedition.objects.create(
                ville_depart="Tunis",
                ville_arrive=city,
                poids_kg=Decimal("1000.000"),
                date_souhaite=timezone.localdate() + timedelta(days=7),
                description=f"Transport vers {city} pour le jeu de donnees Jalon 2.",
                entreprise=chargeurs[index % len(chargeurs)],
            )

    def _ensure_offers(self, target):
        while Offre.objects.count() < target:
            created = False
            for expedition in Expedition.objects.filter(statut="publiee").order_by("pk"):
                for vehicule in (
                    Vehicule.objects.filter(disponible=True)
                    .select_related("entreprise")
                    .order_by("pk")
                ):
                    transporteur = vehicule.entreprise
                    if transporteur.type_entreprise != "transporteur":
                        continue
                    if Offre.objects.filter(
                        expedition=expedition,
                        transporteur=transporteur,
                        statut="proposee",
                    ).exists():
                        continue

                    limites = CAPACITE_INDICATIVE.get(vehicule.type_vehicule)
                    if (
                        limites is None
                        or expedition.poids_kg < limites["min"]
                        or expedition.poids_kg > limites["max"]
                        or vehicule.capacite_kg < expedition.poids_kg
                    ):
                        continue

                    Offre.objects.create(
                        expedition=expedition,
                        vehicule=vehicule,
                        transporteur=transporteur,
                        prix=Decimal("250.000"),
                        delai_jours=3,
                    )
                    created = True
                    break
                if created:
                    break

            if not created:
                raise CommandError(
                    "Could not create enough valid offers from the available "
                    "published expeditions and vehicles."
                )

    def _report_final_data(self):
        counts = {
            "chargeurs": Entreprise.objects.filter(type_entreprise="chargeur").count(),
            "transporteurs": Entreprise.objects.filter(
                type_entreprise="transporteur"
            ).count(),
            "vehicles": Vehicule.objects.count(),
            "expeditions": Expedition.objects.count(),
            "offers": Offre.objects.count(),
        }
        self.stdout.write(f"Final counts: {counts}")
        for kind in ("chargeur", "transporteur"):
            entreprise = Entreprise.objects.filter(type_entreprise=kind).order_by("pk").first()
            if entreprise is not None:
                self.stdout.write(f"{kind} PK: {entreprise.pk}")
        self.stdout.write(
            "Requested destinations: "
            + ", ".join(
                city
                for city in DESTINATIONS
                if Expedition.objects.filter(ville_arrive__iexact=city).exists()
            )
        )

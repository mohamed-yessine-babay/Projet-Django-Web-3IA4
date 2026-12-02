from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from EntrepriseApp.models import Entreprise, Utilisateur
from ExpeditionApp.models import Expedition
from OffreApp.models import Offre
from VehiculeApp.models import Vehicule


class OffreAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/offres/"

        self.chargeur = self.create_company(
            "offre_chargeur",
            "offre.chargeur@gmail.com",
            "chargeur",
            "1234567/A/B/M201",
        )
        self.transporteur = self.create_company(
            "offre_transporteur",
            "offre.transporteur@gmail.com",
            "transporteur",
            "1234568/A/B/M202",
        )
        self.autre_transporteur = self.create_company(
            "offre_autre_transporteur",
            "offre.autre.transporteur@gmail.com",
            "transporteur",
            "1234569/A/B/M203",
        )
        self.vehicule = self.create_vehicle(
            "OFF-VEH-001",
            self.transporteur,
        )
        self.autre_vehicule = self.create_vehicle(
            "OFF-VEH-002",
            self.autre_transporteur,
        )
        self.expedition = Expedition.objects.create(
            ville_depart="Sfax",
            ville_arrive="Tunis",
            poids_kg="1000.000",
            date_souhaite=date.today() + timedelta(days=7),
            description="Expedition propre au test offre",
            entreprise=self.chargeur,
        )

    def create_company(self, username, email, role, matricule):
        gerant = Utilisateur.objects.create_user(
            username=username,
            email=email,
            role=role,
        )
        return Entreprise.objects.create(
            raison_sociale=f"Entreprise {username}",
            matricule_fiscal=matricule,
            type_entreprise=role,
            adress="Adresse de test valide a Tunis",
            gerant=gerant,
        )

    def create_vehicle(self, immatriculation, entreprise):
        return Vehicule.objects.create(
            immatriculation=immatriculation,
            type_vehicule="camionnette",
            capacite_kg=1200,
            disponible=True,
            entreprise=entreprise,
        )

    def offer_payload(self, **overrides):
        payload = {
            "prix": "100.000",
            "delai_jours": 3,
            "expedition": self.expedition.pk,
            "vehicule": self.vehicule.pk,
            "transporteur": self.transporteur.pk,
        }
        payload.update(overrides)
        return payload

    def create_offer(self):
        return Offre.objects.create(
            prix=Decimal("100.000"),
            delai_jours=3,
            expedition=self.expedition,
            vehicule=self.vehicule,
            transporteur=self.transporteur,
        )

    def test_list_retrieve_and_unknown_id(self):
        list_response = self.client.get(self.list_url)
        offer = self.create_offer()
        detail_response = self.client.get(f"{self.list_url}{offer.pk}/")
        missing_response = self.client.get(f"{self.list_url}9999/")

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(missing_response.status_code, 404)

    def test_valid_create_returns_201(self):
        response = self.client.post(
            self.list_url,
            self.offer_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Offre.objects.filter(pk=response.data["id"]).exists())

    def test_invalid_transporteur_and_vehicle_owner_return_400(self):
        invalid_cases = (
            self.offer_payload(transporteur=self.chargeur.pk),
            self.offer_payload(vehicule=self.autre_vehicule.pk),
        )
        for payload in invalid_cases:
            with self.subTest(payload=payload):
                response = self.client.post(
                    self.list_url,
                    payload,
                    format="json",
                )
                self.assertEqual(response.status_code, 400)

    def test_put_patch_and_delete(self):
        offer = self.create_offer()
        detail_url = f"{self.list_url}{offer.pk}/"
        full_update = self.client.put(
            detail_url,
            self.offer_payload(prix="125.000"),
            format="json",
        )
        incomplete_update = self.client.put(
            detail_url,
            {"prix": "125.000"},
            format="json",
        )
        patch_response = self.client.patch(
            detail_url,
            {"delai_jours": 4},
            format="json",
        )
        delete_response = self.client.delete(detail_url)
        second_delete_response = self.client.delete(detail_url)

        self.assertEqual(full_update.status_code, 200)
        self.assertEqual(incomplete_update.status_code, 400)
        self.assertEqual(patch_response.status_code, 200)
        self.assertEqual(delete_response.status_code, 204)
        self.assertEqual(second_delete_response.status_code, 404)

    def test_expedition_offres_action_returns_200_and_404(self):
        self.create_offer()

        response = self.client.get(
            f"/api/expeditions/{self.expedition.pk}/offres/"
        )
        missing_response = self.client.get("/api/expeditions/9999/offres/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(missing_response.status_code, 404)

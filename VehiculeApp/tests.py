from datetime import date, timedelta

from django.test import TestCase
from rest_framework.test import APIClient

from EntrepriseApp.models import Entreprise, Utilisateur
from ExpeditionApp.models import Expedition
from VehiculeApp.models import Vehicule


class VehiculeAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/vehicules/"

        chargeur_user = Utilisateur.objects.create_user(
            username="vehicule_chargeur",
            email="vehicule.chargeur@gmail.com",
            role="chargeur",
        )
        self.chargeur = Entreprise.objects.create(
            raison_sociale="Chargeur vehicule test",
            matricule_fiscal="1234567/A/B/M101",
            type_entreprise="chargeur",
            adress="Adresse de test valide a Tunis",
            gerant=chargeur_user,
        )
        transporteur_user = Utilisateur.objects.create_user(
            username="vehicule_transporteur",
            email="vehicule.transporteur@gmail.com",
            role="transporteur",
        )
        self.transporteur = Entreprise.objects.create(
            raison_sociale="Transporteur vehicule test",
            matricule_fiscal="1234568/A/B/M102",
            type_entreprise="transporteur",
            adress="Adresse de test valide a Sfax",
            gerant=transporteur_user,
        )
        self.vehicule = Vehicule.objects.create(
            immatriculation="VHL-TEST-001",
            type_vehicule="camionnette",
            capacite_kg=1200,
            disponible=True,
            entreprise=self.transporteur,
        )
        self.expedition = Expedition.objects.create(
            ville_depart="Sfax",
            ville_arrive="Tunis",
            poids_kg="1000.000",
            date_souhaite=date.today() + timedelta(days=7),
            description="Expedition propre au test vehicule",
            entreprise=self.chargeur,
        )

    def vehicle_payload(self, **overrides):
        payload = {
            "immatriculation": "VHL-API-001",
            "type_vehicule": "camionnette",
            "capacite_kg": 1000,
            "disponible": True,
            "entreprise": self.transporteur.pk,
        }
        payload.update(overrides)
        return payload

    def test_list_retrieve_and_unknown_id(self):
        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(f"{self.list_url}{self.vehicule.pk}/")
        missing_response = self.client.get(f"{self.list_url}9999/")

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(missing_response.status_code, 404)

    def test_valid_create_returns_201(self):
        response = self.client.post(
            self.list_url,
            self.vehicle_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Vehicule.objects.filter(pk=response.data["id"]).exists())

    def test_invalid_capacity_and_owner_return_400(self):
        invalid_cases = (
            self.vehicle_payload(
                immatriculation="VHL-API-002",
                capacite_kg=0,
            ),
            self.vehicle_payload(
                immatriculation="VHL-API-003",
                entreprise=self.chargeur.pk,
            ),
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
        full_update = self.client.put(
            f"{self.list_url}{self.vehicule.pk}/",
            self.vehicle_payload(immatriculation="VHL-PUT-001"),
            format="json",
        )
        incomplete_update = self.client.put(
            f"{self.list_url}{self.vehicule.pk}/",
            {"disponible": False},
            format="json",
        )
        patch_response = self.client.patch(
            f"{self.list_url}{self.vehicule.pk}/",
            {"disponible": False},
            format="json",
        )
        delete_response = self.client.delete(
            f"{self.list_url}{self.vehicule.pk}/"
        )
        second_delete_response = self.client.delete(
            f"{self.list_url}{self.vehicule.pk}/"
        )

        self.assertEqual(full_update.status_code, 200)
        self.assertEqual(incomplete_update.status_code, 400)
        self.assertEqual(patch_response.status_code, 200)
        self.assertEqual(delete_response.status_code, 204)
        self.assertEqual(second_delete_response.status_code, 404)

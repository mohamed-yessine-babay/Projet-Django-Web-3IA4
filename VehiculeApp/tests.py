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

        self.chargeur_user = Utilisateur.objects.create_user(
            username="vehicule_chargeur",
            email="vehicule.chargeur@gmail.com",
            role="chargeur",
        )
        self.chargeur = Entreprise.objects.create(
            raison_sociale="Chargeur vehicule test",
            matricule_fiscal="1234567/A/B/M101",
            type_entreprise="chargeur",
            adress="Adresse de test valide a Tunis",
            gerant=self.chargeur_user,
        )
        self.transporteur_user = Utilisateur.objects.create_user(
            username="vehicule_transporteur",
            email="vehicule.transporteur@gmail.com",
            role="transporteur",
        )
        self.transporteur = Entreprise.objects.create(
            raison_sociale="Transporteur vehicule test",
            matricule_fiscal="1234568/A/B/M102",
            type_entreprise="transporteur",
            adress="Adresse de test valide a Sfax",
            gerant=self.transporteur_user,
        )
        self.autre_transporteur_user = Utilisateur.objects.create_user(
            username="vehicule_autre_transporteur",
            email="vehicule.autre.transporteur@gmail.com",
            role="transporteur",
        )
        self.autre_transporteur = Entreprise.objects.create(
            raison_sociale="Autre Transporteur vehicule test",
            matricule_fiscal="1234569/A/B/M103",
            type_entreprise="transporteur",
            adress="Adresse de test valide a Sousse",
            gerant=self.autre_transporteur_user,
        )
        self.admin_user = Utilisateur.objects.create_user(
            username="admin_vehicule_test",
            email="admin.vehicule@gmail.com",
            role="Admin",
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
        self.client.force_authenticate(user=self.transporteur_user)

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

    def test_invalid_capacity_returns_400_and_entreprise_is_deduced(self):
        bad_response = self.client.post(
            self.list_url,
            self.vehicle_payload(immatriculation="VHL-API-002", capacite_kg=0),
            format="json",
        )
        self.assertEqual(bad_response.status_code, 400)

        spoof_response = self.client.post(
            self.list_url,
            self.vehicle_payload(
                immatriculation="VHL-API-003",
                entreprise=self.autre_transporteur.pk,
            ),
            format="json",
        )
        self.assertEqual(spoof_response.status_code, 201)
        self.assertEqual(spoof_response.data["entreprise"], self.transporteur.pk)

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

    def test_vehicule_permissions_and_anonymous_401(self):
        detail_url = f"{self.list_url}{self.vehicule.pk}/"

        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(self.list_url).status_code, 401)

        self.client.force_authenticate(user=self.chargeur_user)
        self.assertEqual(self.client.get(self.list_url).status_code, 200)
        self.assertEqual(
            self.client.post(
                self.list_url,
                self.vehicle_payload(immatriculation="VHL-CHG-001"),
                format="json",
            ).status_code,
            403,
        )

        self.client.force_authenticate(user=self.autre_transporteur_user)
        self.assertEqual(
            self.client.patch(detail_url, {"disponible": False}, format="json").status_code,
            403,
        )
        self.assertEqual(self.client.delete(detail_url).status_code, 403)

        self.client.force_authenticate(user=self.admin_user)
        self.assertEqual(
            self.client.patch(detail_url, {"disponible": False}, format="json").status_code,
            200,
        )
        self.assertEqual(self.client.delete(detail_url).status_code, 204)

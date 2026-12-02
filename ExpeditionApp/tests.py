from datetime import date, timedelta

from django.test import TestCase
from rest_framework.test import APIClient

from EntrepriseApp.models import Entreprise, Utilisateur
from ExpeditionApp.models import Expedition


class ExpeditionAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/expeditions/"

        self.chargeur_user = Utilisateur.objects.create_user(
            username="chargeur_test",
            email="chargeur.test@gmail.com",
            role="chargeur",
        )
        self.chargeur = Entreprise.objects.create(
            raison_sociale="Chargeur de test",
            matricule_fiscal="1234567/A/B/M001",
            type_entreprise="chargeur",
            adress="Adresse de test valide a Tunis",
            gerant=self.chargeur_user,
        )

        self.autre_chargeur_user = Utilisateur.objects.create_user(
            username="chargeur_autre_test",
            email="chargeur.autre@gmail.com",
            role="chargeur",
        )
        self.autre_chargeur = Entreprise.objects.create(
            raison_sociale="Autre Chargeur de test",
            matricule_fiscal="1234569/A/B/M003",
            type_entreprise="chargeur",
            adress="Adresse de test valide a Sousse",
            gerant=self.autre_chargeur_user,
        )

        self.transporteur_user = Utilisateur.objects.create_user(
            username="transporteur_test",
            email="transporteur.test@gmail.com",
            role="transporteur",
        )
        self.transporteur = Entreprise.objects.create(
            raison_sociale="Transporteur de test",
            matricule_fiscal="1234568/A/B/M002",
            type_entreprise="transporteur",
            adress="Adresse de test valide a Sfax",
            gerant=self.transporteur_user,
        )

        self.admin_user = Utilisateur.objects.create_user(
            username="admin_expedition_test",
            email="admin.expedition@gmail.com",
            role="Admin",
        )

        self.expedition = Expedition.objects.create(
            ville_depart="Sfax",
            ville_arrive="Tunis",
            poids_kg="10.000",
            date_souhaite=date.today() + timedelta(days=7),
            description="Expedition de test",
            entreprise=self.chargeur,
        )
        self.detail_url = f"{self.list_url}{self.expedition.pk}/"
        self.client.force_authenticate(user=self.chargeur_user)

    def valid_payload(self, **overrides):
        payload = {
            "ville_depart": "Sfax",
            "ville_arrive": "Tunis",
            "poids_kg": "12.000",
            "date_souhaite": (date.today() + timedelta(days=10)).isoformat(),
            "description": "Nouvelle expedition de test",
            "entreprise": self.chargeur.pk,
        }
        payload.update(overrides)
        return payload

    def test_valid_post_creates_expedition_with_reference(self):
        response = self.client.post(
            self.list_url,
            self.valid_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["reference"].startswith("EXP-"))
        self.assertTrue(
            Expedition.objects.filter(reference=response.data["reference"]).exists()
        )

    def test_negative_and_zero_weights_return_400(self):
        for weight in ("-5", "0"):
            with self.subTest(weight=weight):
                response = self.client.post(
                    self.list_url,
                    self.valid_payload(poids_kg=weight),
                    format="json",
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn("poids_kg", response.data)

    def test_spoofed_entreprise_is_ignored_and_assigned_from_user(self):
        response = self.client.post(
            self.list_url,
            self.valid_payload(entreprise=self.autre_chargeur.pk),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["entreprise"], self.chargeur.pk)

    def test_equal_cities_return_400_after_normalization(self):
        for departure, arrival in (
            ("Sfax", "Sfax"),
            ("  Sfax ", "sFaX"),
        ):
            with self.subTest(departure=departure, arrival=arrival):
                response = self.client.post(
                    self.list_url,
                    self.valid_payload(
                        ville_depart=departure,
                        ville_arrive=arrival,
                    ),
                    format="json",
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn("ville_arrive", response.data)

    def test_past_date_returns_400(self):
        past_date = (date.today() - timedelta(days=1)).isoformat()
        response = self.client.post(
            self.list_url,
            self.valid_payload(date_souhaite=past_date),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("date_souhaite", response.data)

    def test_partial_patch_updates_description(self):
        response = self.client.patch(
            self.detail_url,
            {"description": "Description modifiee"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.expedition.refresh_from_db()
        self.assertEqual(self.expedition.description, "Description modifiee")

    def test_incomplete_put_returns_400(self):
        response = self.client.put(
            self.detail_url,
            {"description": "Remplacement incomplet"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_expedition_returns_404(self):
        response = self.client.get(f"{self.list_url}9999/")

        self.assertEqual(response.status_code, 404)

    def test_delete_returns_204_then_404(self):
        first_response = self.client.delete(self.detail_url)
        second_response = self.client.delete(self.detail_url)

        self.assertEqual(first_response.status_code, 204)
        self.assertEqual(second_response.status_code, 404)

    def test_anonymous_and_invalid_token_return_401(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(self.list_url).status_code, 401)
        self.assertEqual(
            self.client.get(self.list_url, HTTP_AUTHORIZATION="Token abc").status_code,
            401,
        )

    def test_role_and_ownership_permissions(self):
        self.client.force_authenticate(user=self.transporteur_user)
        self.assertEqual(self.client.get(self.list_url).status_code, 200)
        self.assertEqual(
            self.client.post(self.list_url, self.valid_payload(), format="json").status_code,
            403,
        )
        self.assertEqual(self.client.delete(self.detail_url).status_code, 403)

        self.client.force_authenticate(user=self.autre_chargeur_user)
        self.assertEqual(
            self.client.patch(
                self.detail_url,
                {"description": "Non autorise"},
                format="json",
            ).status_code,
            403,
        )
        self.assertEqual(self.client.delete(self.detail_url).status_code, 403)

        self.client.force_authenticate(user=self.admin_user)
        self.assertEqual(self.client.delete(self.detail_url).status_code, 204)

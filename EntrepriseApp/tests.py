from django.test import TestCase
from django.urls import reverse
from datetime import date, timedelta
from rest_framework.test import APIClient

from ExpeditionApp.models import Expedition
from VehiculeApp.models import Vehicule
from .models import Utilisateur
from .models import Entreprise


class RegistrationViewTests(TestCase):
    def test_registration_creates_account_and_redirects_to_login(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "nouveau",
                "email": "nouveau@gmail.com",
                "telephone": "12345678",
                "role": "transporteur",
                "password1": "StrongPassword!837",
                "password2": "StrongPassword!837",
            },
        )

        self.assertRedirects(response, reverse("login"))
        user = Utilisateur.objects.get(username="nouveau")
        self.assertEqual(user.role, "transporteur")
        self.assertTrue(user.check_password("StrongPassword!837"))

    def test_registration_does_not_allow_admin_role(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "nonadmin",
                "email": "nonadmin@gmail.com",
                "role": "Admin",
                "password1": "StrongPassword!837",
                "password2": "StrongPassword!837",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Utilisateur.objects.filter(username="nonadmin").exists())


class EntrepriseAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/entreprises/"

        self.chargeur_user = Utilisateur.objects.create_user(
            username="entreprise_chargeur",
            email="entreprise.chargeur@gmail.com",
            password="WorkshopPassword1!",
            role="chargeur",
        )
        self.chargeur = Entreprise.objects.create(
            raison_sociale="Chargeur entreprise test",
            matricule_fiscal="1234567/A/B/M301",
            type_entreprise="chargeur",
            adress="Adresse de test valide a Tunis",
            gerant=self.chargeur_user,
        )
        self.transporteur_user = Utilisateur.objects.create_user(
            username="entreprise_transporteur",
            email="entreprise.transporteur@gmail.com",
            password="WorkshopPassword1!",
            role="transporteur",
        )
        self.transporteur = Entreprise.objects.create(
            raison_sociale="Transporteur entreprise test",
            matricule_fiscal="1234568/A/B/M302",
            type_entreprise="transporteur",
            adress="Adresse de test valide a Sfax",
            gerant=self.transporteur_user,
        )
        self.client.force_authenticate(user=self.chargeur_user)
        self.vehicule = Vehicule.objects.create(
            immatriculation="ENT-VEH-001",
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
            description="Expedition propre au test entreprise",
            entreprise=self.chargeur,
        )

    def test_list_and_retrieve_do_not_expose_user_fields(self):
        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(f"{self.list_url}{self.chargeur.pk}/")
        missing_response = self.client.get(f"{self.list_url}9999/")

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(missing_response.status_code, 404)
        self.assertEqual(detail_response.data["gerant"], self.chargeur.gerant_id)
        self.assertNotIn("username", detail_response.data)
        self.assertNotIn("password", detail_response.data)

    def test_write_methods_return_405(self):
        detail_url = f"{self.list_url}{self.chargeur.pk}/"

        post_response = self.client.post(self.list_url, {}, format="json")
        put_response = self.client.put(detail_url, {}, format="json")
        patch_response = self.client.patch(detail_url, {}, format="json")
        delete_response = self.client.delete(detail_url)

        self.assertEqual(post_response.status_code, 405)
        self.assertEqual(put_response.status_code, 405)
        self.assertEqual(patch_response.status_code, 405)
        self.assertEqual(delete_response.status_code, 405)

    def test_anonymous_request_returns_401(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 401)

    def test_drf_token_and_jwt_authentication(self):
        self.client.force_authenticate(user=None)

        token_resp = self.client.post(
            "/api/auth/token/",
            {"username": "entreprise_chargeur", "password": "WorkshopPassword1!"},
            format="json",
        )
        self.assertEqual(token_resp.status_code, 200)
        drf_token = token_resp.data["token"]
        self.assertEqual(
            self.client.get(
                self.list_url,
                HTTP_AUTHORIZATION=f"Token {drf_token}",
            ).status_code,
            200,
        )

        jwt_resp = self.client.post(
            "/api/auth/jwt/",
            {"username": "entreprise_chargeur", "password": "WorkshopPassword1!"},
            format="json",
        )
        self.assertEqual(jwt_resp.status_code, 200)
        access = jwt_resp.data["access"]
        refresh = jwt_resp.data["refresh"]

        self.assertEqual(
            self.client.get(
                self.list_url,
                HTTP_AUTHORIZATION=f"Bearer {access}",
            ).status_code,
            200,
        )
        tampered = access[:-1] + ("A" if access[-1] != "A" else "B")
        self.assertEqual(
            self.client.get(
                self.list_url,
                HTTP_AUTHORIZATION=f"Bearer {tampered}",
            ).status_code,
            401,
        )

        refresh_resp = self.client.post(
            "/api/auth/jwt/refresh/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(refresh_resp.status_code, 200)
        self.assertEqual(
            self.client.get(
                self.list_url,
                HTTP_AUTHORIZATION=f"Bearer {refresh_resp.data['access']}",
            ).status_code,
            200,
        )

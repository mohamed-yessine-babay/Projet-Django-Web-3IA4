# Workshop DRF — Partie A

## A1.1 — Inventaire des règles du modèle

| Règle | Emplacement observé |
|---|---|
| `poids_kg` strictement positif | Validateur `MinValueValidator(Decimal('0.001'))` |
| L'entreprise doit être un chargeur | `Expedition.clean()` ; `save()` appelle `full_clean()` |
| Les villes de départ et d'arrivée doivent différer | Absente du modèle |
| `date_souhaite` ne doit pas être passée | Absente du modèle |

Le `full_clean()` demandé avant l'ajout des validations du serializer a retourné des erreurs pour `poids_kg` et `entreprise`, mais aucune pour les villes identiques ni pour la date passée.

## A2 — CRUD avec APIView, avant validation métier du serializer

| Requête | Code HTTP observé |
|---|---:|
| GET liste | 200 |
| POST valide | 201 |
| POST poids négatif | 400 |
| GET d'une expédition | 200 |
| GET PK 9999 | 404 |
| PUT complet | 200 |
| PUT incomplet | 400 |
| PATCH description | 200 |
| DELETE | 204 |
| DELETE à nouveau | 404 |

## A2.1 — POST avant validation métier du serializer

Résultats de `ExpeditionSerializer.is_valid()` :

| Cas | `is_valid()` observé |
|---|---|
| Données valides | `True` |
| `poids_kg = -5` | `False` |
| Entreprise transporteur (PK 1) | `True` |

Résultats HTTP observés avant l'ajout de `validate()` et `validate_date_souhaite()` :

| Scénario POST | Code HTTP observé | Résultat observé |
|---|---:|---|
| Valide | 201 | Expédition créée |
| `poids_kg = -5` | 400 | Rejeté par le validateur de poids |
| `poids_kg = 0` | 400 | Rejeté par le validateur de poids |
| Entreprise transporteur | 500 | `ValidationError` levée pendant `save()` |
| `ville_arrive == ville_depart` | 201 | Expédition créée |
| `date_souhaite` passée | 201 | Expédition créée |

Les expéditions de test créées par ces POST ont ensuite été supprimées.

## A2.4 — Résultats après validation du serializer

| Scénario | Code HTTP observé | Réponse observée |
|---|---:|---|
| POST valide | 201 | Référence générée : `EXP-26-00008` |
| POST `poids_kg = -5` | 400 | `poids_kg`: « Le poids doit être positif. » |
| POST `poids_kg = 0` | 400 | `poids_kg`: « Le poids doit être positif. » |
| POST avec entreprise transporteur | 400 | `entreprise`: seule une entreprise de type chargeur peut publier |
| POST avec villes identiques | 400 | `ville_arrive`: la ville d'arrivée doit différer de la ville de départ |
| POST avec date passée | 400 | `date_souhaite`: la date souhaitée ne peut pas être antérieure à aujourd'hui |
| PATCH description uniquement | 200 | Mise à jour partielle acceptée |
| PATCH vers la ville de départ | 400 | Erreur sur `ville_arrive` |
| PUT d'une expédition à date passée avec une nouvelle date valide | 200 | Remplacement accepté |

## API REST

| Endpoint | Méthodes |
|---|---|
| `/api/` | GET — racine du `DefaultRouter` |
| `/api/entreprises/` | GET |
| `/api/entreprises/<int:pk>/` | GET |
| `/api/expeditions/` | GET, POST |
| `/api/expeditions/<int:pk>/` | GET, PUT, PATCH, DELETE |
| `/api/expeditions/<int:pk>/offres/` | GET — offres de l'expédition |
| `/api/offres/` | GET, POST |
| `/api/offres/<int:pk>/` | GET, PUT, PATCH, DELETE |
| `/api/vehicules/` | GET, POST |
| `/api/vehicules/<int:pk>/` | GET, PUT, PATCH, DELETE |

## Réponses aux questions

### Question 1
À rédiger

### Question 2
À rédiger

### Question 3
À rédiger

### Question 4
À rédiger

### Question 5
À rédiger

### Question 6
À rédiger

---

## Workshop Sécurité — Partie A

### Comptes de test utilisés

| Compte (`username`) | Rôle | Entreprise liée |
|---|---|---|
| `chargeur_a` | `chargeur` | Entreprise chargeur A |
| `chargeur_b` | `chargeur` | Entreprise chargeur B |
| `transporteur_a` | `transporteur` | Entreprise transporteur A |
| `transporteur_b` | `transporteur` | Entreprise transporteur B |
| `admin_a` | `Admin` (Administrateur) | — |

### Étape A1 — Trois failles observées sur l'API ouverte

1. **Création anonyme autorisée** : `POST /api/expeditions/` sans authentification a retourné `201 Created` et créé une expédition en base.
2. **Suppression anonyme autorisée** : `DELETE /api/expeditions/<id>/` sans authentification a retourné `204 No Content` et supprimé la ressource.
3. **Usurpation du champ `entreprise`** : le client pouvait choisir librement la valeur du champ `entreprise` dans le corps de la requête `POST`, permettant de publier une expédition au nom d'une autre entreprise.

### Étape A5 — Matrice de tests 401 / 403

| # | Compte | Requête | Attendu | Observé |
|---|---|---|---|---|
| 1 | Anonyme | `GET /api/expeditions/` | 401 | 401 |
| 2 | Token invalide | `GET` avec `Authorization: Token abc` | 401 | 401 |
| 3 | `chargeur_a` | `GET /api/expeditions/` | 200 | 200 |
| 4 | `transporteur_a` | `POST /api/expeditions/` | 403 | 403 |
| 5 | `chargeur_a` | `POST` valide (avec `entreprise` usurpée dans le corps) | 201, `entreprise` = A | 201, `entreprise` = A |
| 6 | `chargeur_a` | `PATCH` d'une expédition de `chargeur_b` | 403 | 403 |
| 7 | `chargeur_a` | `PATCH` de sa propre expédition | 200 | 200 |
| 8 | `chargeur_a` | `DELETE` de sa propre expédition | 204 | 204 |
| 9 | `admin_a` | `DELETE` d'une expédition de test de `chargeur_b` | 204 | 204 |
| 10 | `transporteur_a` | `DELETE` de n'importe quelle expédition | 403 | 403 |

### Questions — Partie A

1. **Pourquoi le cas 1 renvoie-t-il 401 alors que le cas 4 renvoie 403 ?**
   Le cas 1 échoue à l'étape d'**authentification** : aucun identifiant valide n'est fourni, et le premier authentifieur (`TokenAuthentication`, puis `JWTAuthentication` en Partie B) fournit un en-tête `WWW-Authenticate`, ce qui amène DRF à répondre `401 Unauthorized`. Le cas 4 concerne `transporteur_a`, qui est bien authentifié, mais échoue à l'étape d'**autorisation** (`IsChargeur`) : DRF répond `403 Forbidden`.
2. **Effet de `SessionAuthentication` en premier dans `DEFAULT_AUTHENTICATION_CLASSES` :**
   Une requête anonyme sur `GET /api/expeditions/` renvoie **`403 Forbidden`** au lieu de `401 Unauthorized`, car `SessionAuthentication.authenticate_header()` retourne `None` (pas de défi `WWW-Authenticate`). L'ordre d'origine avec `TokenAuthentication` (puis `JWTAuthentication`) en premier a ensuite été rétabli.
3. **Un chargeur peut encore modifier le `statut` de sa propre expédition via `PATCH` (ex. la déclarer « livrée »). Est-ce acceptable ? Que faudrait-il prévoir ?**
   Non, ce n'est pas acceptable : le statut suit un workflow métier (`publiee` → `attribuee` → `en_cours` → `livree` / `annulee`) impliquant aussi le transporteur et l'acceptation d'offre. Il faudrait passer `statut` en lecture seule sur le serializer CRUD général (ou restreindre les transitions autorisées dans la validation) et exposer des actions dédiées (`@action`) vérifiant le rôle et l'état courant pour chaque transition.

---

## Sécurité

### Matrice des droits finale

| Ressource / Endpoint | Lecture (`GET`) | Création (`POST`) | Modification / Suppression (`PUT`, `PATCH`, `DELETE`) |
|---|---|---|---|
| `Expedition` (`/api/expeditions/`) | Tout utilisateur authentifié | `chargeur` uniquement (`entreprise` déduite de l'utilisateur) | `chargeur` propriétaire de l'expédition ou `Admin` |
| Offres d'une expédition (`/api/expeditions/{id}/offres/`) | `chargeur` propriétaire de l'expédition ou `Admin` | — | — |
| `Offre` (`/api/offres/`) | `Admin` : toutes ; `transporteur` : ses offres ; `chargeur` : offres reçues sur ses expéditions | `transporteur` uniquement (`transporteur` déduit de l'utilisateur, véhicule vérifié comme appartenant à son entreprise) | `transporteur` propriétaire de l'offre ou `Admin` |
| `Vehicule` (`/api/vehicules/`) | Tout utilisateur authentifié | `transporteur` uniquement (`entreprise` déduite de l'utilisateur) | `transporteur` propriétaire du véhicule ou `Admin` |
| `Entreprise` (`/api/entreprises/`) | Tout utilisateur authentifié | Non exposé (lecture seule, 405) | Non exposé (lecture seule, 405) |

### Comparaison Token DRF et JWT (SimpleJWT)

| Critère | Token DRF | JWT (`SimpleJWT`) |
|---|---|---|
| Où est-il vérifié ? | Requête en base de données (`authtoken_token`) à chaque appel | Localement (stateless) par vérification de la signature cryptographique avec `SECRET_KEY` |
| Durée de vie | Illimitée par défaut (pas d'expiration native) | Courte pour l'`access` token (15 min ici), renouvelable via `refresh` token (1 jour ici) |
| Comment le révoquer ? | Suppression immédiate de la ligne en base | Attente de l'expiration de l'`access` token (ou liste noire / rotation côté serveur pour le `refresh` token) |
| Idéal pour… | Scripts internes, intégrations simples nécessitant une révocation instantanée | Applications mobiles, SPA et architectures distribuées / microservices |

### Questions — Partie B

- **Pourquoi ne faut-il jamais mettre d'information secrète dans un JWT ?**
  La partie centrale (*payload*) d'un JWT signé (JWS) est uniquement **encodée en Base64URL, pas chiffrée**. N'importe qui interceptant le jeton peut en lire le contenu localement sans connaître la `SECRET_KEY` (la signature assure l'intégrité et l'authenticité, pas la confidentialité).
- **Pourquoi un transporteur ne doit-il pas voir les offres de ses concurrents ?**
  Les offres contiennent les prix et délais proposés par chaque transporteur. Les exposer sur `/api/offres/` ou `/api/expeditions/{id}/offres/` révélerait des informations commerciales sensibles aux concurrents, permettant de sous-enchérir de manière déloyale ou de fausser la concurrence.

### Résultat des tests automatisés

Commande exécutée : `uv run python manage.py test -v 2`

- **28 tests exécutés : 28 réussis (`OK`)**, 0 échec, 0 erreur, 0 avertissement Django (`System check identified no issues`).
- Couverture vérifiée :
  - `EntrepriseApp` : inscription, lecture seule de `EntrepriseViewSet`, rejet anonyme `401`, authentification DRF Token et JWT (`/api/auth/token/`, `/api/auth/jwt/`, `/api/auth/jwt/refresh/`, rejet d'un JWT falsifié `401`).
  - `ExpeditionApp` : validations métier, `401` anonyme/token invalide, `403` par rôle et propriétaire, `entreprise` déduite de l'utilisateur authentifié, accès `Admin`.
  - `VehiculeApp` : `401` anonyme, `403` chargeur/autre transporteur, `entreprise` déduite de l'utilisateur, accès `Admin`.
  - `OffreApp` : `401` anonyme, `403` chargeur, `transporteur` déduit de l'utilisateur, validation de propriété du véhicule, queryset filtré selon le rôle (`Admin`, `transporteur`, `chargeur`), restriction de `/api/expeditions/{id}/offres/` au chargeur propriétaire ou `Admin`.
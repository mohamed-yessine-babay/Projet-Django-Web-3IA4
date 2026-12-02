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
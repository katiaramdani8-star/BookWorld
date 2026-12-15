# BookWorld — Projet final DataBird

**Katia Ramdani**

## Objectif
Construire un pipeline ETL qui centralise les ventes de livres, calcule les chiffres d'affaires en GBP et EUR par pays, puis expose les résultats via une API REST.

## Sources
- `data/sales_raw.csv` : ventes brutes, à récupérer auprès de DataBird.
- `data/bookworld_reference.db` : référentiels pays, canaux et catégories.
- https://books.toscrape.com/ : titres et prix des 20 livres de la première page.
- https://api.frankfurter.dev/v1/latest : dernier taux disponible GBP/EUR.

## Installation
Depuis le dossier contenant `pipeline.py`, dans un environnement Python (Python 3.13 utilisé pendant le développement) :
```bash
python -m pip install -r requirements.txt
```
Les versions sont celles consignées lors du développement. Une connexion Internet est nécessaire pour le scraping et le taux de change.

## Exécuter le pipeline
Placer le CSV source autorisé sous `data/sales_raw.csv`. Il est volontairement exclu du dépôt public car il contient des noms et prénoms. La base de référence est fournie.
```bash
python pipeline.py
```
Le script extrait, nettoie, enrichit, calcule, agrège puis charge les résultats dans `bookworld_final.db`. Les contrôles portent sur les doublons, les valeurs manquantes, les jointures, les totaux et l'intégrité SQLite. Les données existantes sont remplacées lors du chargement transactionnel. Le code NL manquant est ajouté à une copie du référentiel sans modifier la source.

## Lancer l'API
La base finale fournie permet de tester l'API sans relancer le pipeline. Configurer un token secret local avant le lancement.

Windows PowerShell :
```powershell
$env:BOOKWORLD_API_TOKEN = (python -c "import secrets; print(secrets.token_urlsafe(32))")
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```
Linux/macOS :
```bash
export BOOKWORLD_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```
Documentation interactive : http://127.0.0.1:8000/docs

| Endpoint | Authentification | Description |
|---|---|---|
| GET / | Non | Accueil |
| GET /health | Non | Vérifie la disponibilité de la base |
| GET /sales-by-country | Bearer token | Ventes agrégées par pays |

Dans Swagger, cliquer sur **Authorize** et saisir la valeur du token local (consultable uniquement dans son terminal). Ne jamais le publier.
Exemple Linux/macOS dans un terminal où la variable est définie :
```bash
curl http://127.0.0.1:8000/health
curl -H "Authorization: Bearer $BOOKWORLD_API_TOKEN" http://127.0.0.1:8000/sales-by-country
```
Sous PowerShell, utiliser `curl.exe` et le même en-tête avec `$env:BOOKWORLD_API_TOKEN`.

Codes HTTP : 200 (succès), 401 (token absent ou invalide si configuré), 500 (erreur SQL sur les ventes), 503 (base indisponible ou authentification non configurée).

## Fichiers
| Fichier | Rôle |
|---|---|
| `pipeline.py` | Pipeline ETL complet |
| `api.py` | API FastAPI en lecture seule |
| `queries.sql` | Requêtes de consultation et de filtrage des référentiels |
| `schema_final.sql` | Structure et contraintes de la base finale |
| `bookworld_final.db` | Base SQLite alimentée |
| `schema_relationnel.png` | Diagramme relationnel |
| `requirements.txt` | Dépendances Python |
| `.gitignore` | Exclusions du versionnement |
| `data/bookworld_reference.db` | Base source |

## Résultats et protection des données
La base fournie contient 11 pays de référence, 240 ventes détaillées et 8 pays agrégés, pour 603 livres vendus. Les noms et prénoms sont exclus de la base finale par minimisation. Le token est lu dans une variable d'environnement et ne doit pas être publié.

## Limites et améliorations
Le scraping couvre uniquement la première page ; le taux utilisé est le dernier disponible, non le taux historique de chaque commande. L'API est prévue pour un usage local. Un déploiement sécurisé, une planification du pipeline, des taux historiques et des journaux structurés seraient des améliorations possibles.

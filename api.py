
# ==========================================
# PROJET BOOKWORLD
# API REST SECURISEE
# ==========================================

import os
import secrets
import sqlite3

from pathlib import Path
from contextlib import closing

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse


# ==========================================
# 1. CONFIGURATION DE L'API
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

API_DB_PATH = BASE_DIR / "bookworld_final.db"

app = FastAPI(
    title="BookWorld API",
    description="API de consultation des ventes BookWorld",
    version="1.0.0"
)

security = HTTPBearer(auto_error=False)


# ==========================================
# 2. CONNEXION A LA BASE SQLITE
# ==========================================

def get_db_connection():

    try:

        # Connexion en lecture seule
        conn = sqlite3.connect(
            f"{API_DB_PATH.resolve().as_uri()}?mode=ro",
            uri=True
        )

        # Accès aux résultats par nom de colonne
        conn.row_factory = sqlite3.Row

        return conn

    except sqlite3.Error:

        raise HTTPException(
            status_code=503,
            detail="Base de données indisponible"
        )


# ==========================================
# 3. AUTHENTIFICATION PAR TOKEN
# ==========================================

def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    # Récupération du token depuis l'environnement
    expected_token = os.environ.get("BOOKWORLD_API_TOKEN")

    # Vérification de la configuration
    if not expected_token:

        raise HTTPException(
            status_code=503,
            detail="Authentification non configurée"
        )

    # Vérification de la présence du token
    if credentials is None:

        raise HTTPException(
            status_code=401,
            detail="Token manquant",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Récupération du token transmis
    received_token = credentials.credentials

    # Comparaison sécurisée
    if not secrets.compare_digest(
        received_token.encode("utf-8"),
        expected_token.encode("utf-8")
    ):

        raise HTTPException(
            status_code=401,
            detail="Token invalide",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return True


# ==========================================
# 4. ENDPOINT D'ACCUEIL
# ==========================================

@app.get("/")
def home():

    return {
        "message": "Bienvenue sur l'API BookWorld"
    }


# ==========================================
# 5. ENDPOINT DE VERIFICATION DU SERVICE
# ==========================================

@app.get("/health")
def health():

    try:

        # Vérification de la disponibilité de SQLite
        with closing(get_db_connection()) as conn:

            conn.execute("""
                SELECT COUNT(*)
                FROM sales_by_country
            """).fetchone()

        return {
            "status": "ok",
            "service": "BookWorld API",
            "database": "connected"
        }

    except (sqlite3.Error, HTTPException):

        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "service": "BookWorld API",
                "database": "unavailable"
            }
        )


# ==========================================
# 6. ENDPOINT SECURISE DES VENTES PAR PAYS
# ==========================================

@app.get(
    "/sales-by-country",
    dependencies=[Depends(verify_token)]
)
def get_sales_by_country():

    try:

        # Connexion à la base de données
        with closing(get_db_connection()) as conn:

            # Récupération des ventes agrégées
            rows = conn.execute("""
                SELECT
                    country_code,
                    country_name,
                    total_orders,
                    total_quantity,
                    ROUND(total_revenue_gbp, 2)
                        AS total_revenue_gbp,
                    ROUND(total_revenue_eur, 2)
                        AS total_revenue_eur
                FROM sales_by_country
                ORDER BY country_code
            """).fetchall()

            # Conversion en liste de dictionnaires
            results = [dict(row) for row in rows]

        return results

    except sqlite3.Error:

        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la récupération des ventes"
        )

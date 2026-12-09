
# ==================================================
# PROJET BOOKWORLD - PIPELINE ETL
# PHASE 1 : EXTRACTION DES DONNEES
# ==================================================

# Importation des bibliothèques nécessaires
import pandas as pd
import sqlite3
import requests
import math
from bs4 import BeautifulSoup
from pathlib import Path


# Définition des chemins des fichiers
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

CSV_PATH = DATA_DIR / "sales_raw.csv"
DB_PATH = DATA_DIR / "bookworld_reference.db"

BOOKS_URL = "https://books.toscrape.com/"
API_URL = "https://api.frankfurter.dev/v1/latest"


# ==================================================
# 1. EXTRACTION DU FICHIER CSV
# ==================================================

def extract_csv(file_path):

    try:
        # Lecture du fichier de ventes
        sales = pd.read_csv(file_path)

        print("Extraction CSV réussie")
        print("Nombre de lignes :", len(sales))

        return sales

    except FileNotFoundError:
        print("Erreur : fichier CSV introuvable")
        raise

    except pd.errors.ParserError:
        print("Erreur : fichier CSV mal structuré")
        raise


# ==================================================
# 2. EXTRACTION DE LA BASE SQLITE
# ==================================================

def extract_sqlite(db_path):

    conn = None

    try:
        # Connexion en lecture seule
        conn = sqlite3.connect(
            f"{Path(db_path).resolve().as_uri()}?mode=ro",
            uri=True
        )

        # Extraction des trois référentiels
        countries = pd.read_sql_query(
            "SELECT * FROM countries", conn
        )

        channels = pd.read_sql_query(
            "SELECT * FROM channels", conn
        )

        category_rules = pd.read_sql_query(
            "SELECT * FROM category_rules", conn
        )

        print("Extraction SQLite réussie")
        print("Nombre de pays :", len(countries))
        print("Nombre de canaux :", len(channels))
        print("Nombre de catégories :", len(category_rules))

        return countries, channels, category_rules

    except (sqlite3.Error, pd.errors.DatabaseError) as e:
        print("Erreur SQLite :", e)
        raise

    finally:
        # Fermeture de la connexion
        if conn is not None:
            conn.close()


# ==================================================
# 3. EXTRACTION PAR WEB SCRAPING
# ==================================================

def extract_books(url):

    try:
        # Connexion au site
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        # Analyse du HTML
        soup = BeautifulSoup(
            response.content, "html.parser"
        )

        # Identification des livres
        books = soup.find_all(
            "article", class_="product_pod"
        )

        if not books:
            raise ValueError("Aucun livre détecté")

        books_data = []

        # Extraction des titres et des prix
        for book in books:

            title = book.h3.a["title"]

            price = book.find(
                "p", class_="price_color"
            ).text

            price = float(price.replace("£", ""))

            books_data.append({
                "book_name": title,
                "price_gbp": price
            })

        # Création du tableau
        books_df = pd.DataFrame(books_data)

        print("Extraction web scraping réussie")
        print("Nombre de livres :", len(books_df))

        return books_df

    except requests.exceptions.RequestException as e:
        print("Erreur HTTP :", e)
        raise

    except (ValueError, AttributeError, KeyError) as e:
        print("Erreur d'extraction des livres :", e)
        raise


# ==================================================
# 4. EXTRACTION DU TAUX DE CHANGE
# ==================================================

def extract_exchange_rate():

    try:
        # Définition des devises
        params = {
            "base": "GBP",
            "symbols": "EUR"
        }

        # Interrogation de l'API
        response = requests.get(
            API_URL, params=params, timeout=30
        )

        response.raise_for_status()

        # Lecture de la réponse JSON
        data = response.json()

        exchange_rate = float(data["rates"]["EUR"])
        exchange_date = data["date"]

        # Contrôle de validité du taux
        if not math.isfinite(exchange_rate) or exchange_rate <= 0:
            raise ValueError("Taux de change invalide")

        print("Extraction API réussie")
        print("Taux de change :", exchange_rate)
        print("Date de référence :", exchange_date)

        return exchange_rate, exchange_date

    except requests.exceptions.RequestException as e:
        print("Erreur API :", e)
        raise

    except (KeyError, ValueError, TypeError) as e:
        print("Erreur dans les données reçues :", e)
        raise


# ==================================================
# 5. FONCTION PRINCIPALE
# ==================================================


# PHASE 2 : TRANSFORMATION

def clean_sales(sales):

    print("Début du nettoyage des ventes")

    # Création d'une copie des données brutes
    sales_clean = sales.copy()

    # 1. Contrôle des doublons
    duplicates = sales_clean.duplicated().sum()

    if duplicates > 0:
        raise ValueError("Des lignes dupliquées ont été détectées")

    # Contrôle des identifiants de commande
    if sales_clean["order_id"].duplicated().any():
        raise ValueError("Identifiants de commande répétés")

    print("Contrôle des doublons : OK")

    # 2. Contrôle des valeurs manquantes
    sales_clean = sales_clean.replace(
        r"^\s*$", pd.NA, regex=True
    )

    if sales_clean.isna().any().any():
        raise ValueError("Valeurs manquantes détectées")

    print("Contrôle des valeurs manquantes : OK")

    # 3. Conversion des dates
    sales_clean["order_date"] = pd.to_datetime(
        sales_clean["order_date"],
        errors="coerce"
    )

    if sales_clean["order_date"].isna().any():
        raise ValueError("Dates invalides détectées")

    # Standardisation des codes pays
    sales_clean["country_code"] = (
        sales_clean["country_code"].str.strip().str.upper()
    )

    # Standardisation des codes canaux
    sales_clean["channel_code"] = (
        sales_clean["channel_code"].str.strip().str.upper()
    )

    # Standardisation des titres des livres
    sales_clean["book_name"] = (
        sales_clean["book_name"].str.strip()
    )

    print("Contrôle des types et formats : OK")

    # 4. Contrôle des quantités
    if (sales_clean["quantity"] <= 0).any():
        raise ValueError("Quantités invalides détectées")

    # Contrôle des taux de remise
    if (
        (sales_clean["discount_rate"] < 0) |
        (sales_clean["discount_rate"] > 1)
    ).any():
        raise ValueError("Remises invalides détectées")

    print("Contrôle des quantités et remises : OK")

    # 5. Suppression des données personnelles
    sales_clean = sales_clean.drop(
        columns=[
            "customer_first_name",
            "customer_last_name"
        ]
    )

    print("Suppression des noms et prénoms : OK")

    # Confirmation du succès
    print("\nNettoyage terminé avec succès")
    print("Nombre de lignes :", len(sales_clean))
    print("Nombre de colonnes :", len(sales_clean.columns))

    # Retourner les données nettoyées
    return sales_clean


def enrich_sales(sales_clean, countries, channels, books_df):

    print("Début de l'enrichissement des ventes")

    # 1. Préparation du référentiel des pays
    countries_clean = countries[
        ["country_code", "country_name"]
    ].copy()

    # Correction du pays manquant NL
    if "NL" not in countries_clean["country_code"].values:

        missing_country = pd.DataFrame({
            "country_code": ["NL"],
            "country_name": ["Netherlands"]
        })

        countries_clean = pd.concat(
            [countries_clean, missing_country],
            ignore_index=True
        )

        print("Correction du référentiel pays NL : OK")

    # 2. Jointure avec les pays
    sales_enriched = sales_clean.merge(
        countries_clean,
        on="country_code",
        how="left",
        validate="many_to_one"
    )

    # Contrôle des correspondances
    if sales_enriched["country_name"].isna().any():
        raise ValueError("Des pays sans correspondance ont été détectés")

    print("Jointure avec les pays : OK")

    # 3. Jointure avec les canaux de vente
    sales_enriched = sales_enriched.merge(
        channels[["channel_code", "channel_name"]],
        on="channel_code",
        how="left",
        validate="many_to_one"
    )

    # Contrôle des correspondances
    if sales_enriched["channel_name"].isna().any():
        raise ValueError("Des canaux sans correspondance ont été détectés")

    print("Jointure avec les canaux : OK")

    # 4. Préparation du référentiel des livres
    books_clean = books_df.copy()

    books_clean["book_name"] = (
        books_clean["book_name"].str.strip()
    )

    # Jointure avec les prix des livres
    sales_enriched = sales_enriched.merge(
        books_clean[["book_name", "price_gbp"]],
        on="book_name",
        how="left",
        validate="many_to_one"
    )

    # Contrôle des prix manquants
    if sales_enriched["price_gbp"].isna().any():
        raise ValueError("Des ventes sans prix ont été détectées")

    # Contrôle de la validité des prix
    if (
        (~sales_enriched["price_gbp"].map(math.isfinite)) |
        (sales_enriched["price_gbp"] <= 0)
    ).any():
        raise ValueError("Des prix invalides ont été détectés")

    print("Jointure avec les prix : OK")

    # 5. Contrôle de la conservation des lignes
    if len(sales_enriched) != len(sales_clean):
        raise ValueError("Le nombre de ventes a changé")

    print("Conservation des lignes : OK")

    # Confirmation du succès
    print("\nEnrichissement terminé avec succès")
    print("Nombre de lignes :", len(sales_enriched))
    print("Nombre de colonnes :", len(sales_enriched.columns))

    return sales_enriched


def calculate_revenue(sales_enriched, exchange_rate):

    print("Début du calcul du chiffre d'affaires")

    # Création d'une copie des données enrichies
    sales_result = sales_enriched.copy()

    # 1. Vérification du taux de change
    if not math.isfinite(exchange_rate) or exchange_rate <= 0:
        raise ValueError("Taux de change invalide")

    print("Contrôle du taux de change : OK")

    # 2. Calcul du chiffre d'affaires en GBP
    sales_result["revenue_gbp"] = (
        sales_result["quantity"]
        * sales_result["price_gbp"]
        * (1 - sales_result["discount_rate"])
    )

    print("Calcul du chiffre d'affaires GBP : OK")

    # 3. Conversion du chiffre d'affaires en EUR
    sales_result["revenue_eur"] = (
        sales_result["revenue_gbp"] * exchange_rate
    )

    print("Conversion du chiffre d'affaires EUR : OK")

    # 4. Contrôle de la validité des montants
    for column in ["revenue_gbp", "revenue_eur"]:

        if not sales_result[column].map(math.isfinite).all():
            raise ValueError(f"Montants invalides dans {column}")

        if (sales_result[column] < 0).any():
            raise ValueError(f"Montants négatifs dans {column}")

    print("Contrôle des montants : OK")

    # 5. Affichage des résultats
    print("\nCalcul du chiffre d'affaires terminé avec succès")

    print("CA total GBP :",
          round(sales_result["revenue_gbp"].sum(), 2))

    print("CA total EUR :",
          round(sales_result["revenue_eur"].sum(), 2))

    print("Nombre de lignes :", len(sales_result))
    print("Nombre de colonnes :", len(sales_result.columns))

    return sales_result


def aggregate_sales(sales_enriched):

    print("Début de l'agrégation des ventes")

    # 1. Regroupement des ventes par pays
    sales_by_country = sales_enriched.groupby(
        ["country_code", "country_name"],
        as_index=False,
        dropna=False
    ).agg(
        total_orders=("order_id", "nunique"),
        total_quantity=("quantity", "sum"),
        total_revenue_gbp=("revenue_gbp", "sum"),
        total_revenue_eur=("revenue_eur", "sum")
    )

    # 2. Tri des résultats par code pays
    sales_by_country = sales_by_country.sort_values(
        "country_code"
    ).reset_index(drop=True)

    # 3. Affichage des résultats
    print("\nAgrégation terminée avec succès")

    print("Nombre de pays :", len(sales_by_country))

    print("Nombre total de commandes :",
          sales_by_country["total_orders"].sum())

    print("Nombre total de livres vendus :",
          sales_by_country["total_quantity"].sum())

    print("CA total GBP :",
          round(sales_by_country["total_revenue_gbp"].sum(), 2))

    print("CA total EUR :",
          round(sales_by_country["total_revenue_eur"].sum(), 2))

    print("Dimensions :", sales_by_country.shape)

    # 4. Retourner les données agrégées
    return sales_by_country


def validate_results(sales_enriched, sales_by_country):

    print("Début des contrôles de cohérence")

    # 1. Vérification du nombre de commandes
    orders_ok = (
        sales_enriched["order_id"].nunique()
        == sales_by_country["total_orders"].sum()
    )

    # 2. Vérification des quantités vendues
    quantity_ok = (
        sales_enriched["quantity"].sum()
        == sales_by_country["total_quantity"].sum()
    )

    # 3. Vérification du chiffre d'affaires GBP
    revenue_gbp_ok = math.isclose(
        sales_enriched["revenue_gbp"].sum(),
        sales_by_country["total_revenue_gbp"].sum(),
        rel_tol=0,
        abs_tol=0.000001
    )

    # 4. Vérification du chiffre d'affaires EUR
    revenue_eur_ok = math.isclose(
        sales_enriched["revenue_eur"].sum(),
        sales_by_country["total_revenue_eur"].sum(),
        rel_tol=0,
        abs_tol=0.000001
    )

    # 5. Vérification de l'unicité des pays
    countries_ok = sales_by_country["country_code"].is_unique

    # 6. Vérification des valeurs manquantes
    missing_ok = not sales_by_country.isna().any().any()

    # Regroupement des résultats dans un dictionnaire
    checks = {
        "Cohérence des commandes": orders_ok,
        "Cohérence des quantités": quantity_ok,
        "Cohérence du CA GBP": revenue_gbp_ok,
        "Cohérence du CA EUR": revenue_eur_ok,
        "Unicité des codes pays": countries_ok,
        "Absence de valeurs manquantes": missing_ok
    }

    # Affichage du résultat de chaque contrôle
    for name, result in checks.items():
        print(f"{name} : {result}")

    # Validation globale
    if not all(checks.values()):
        raise ValueError(
            "Anomalie détectée après agrégation"
        )

    print("\nTous les contrôles de cohérence sont validés")

    return True



from contextlib import closing

SCHEMA_PATH = BASE_DIR / "schema_final.sql"
FINAL_DB_PATH = BASE_DIR / "bookworld_final.db"


# PHASE 3 : CHARGEMENT AUTOMATISE

def load_data(countries_clean, sales_enriched,
              sales_by_country, schema_path, db_path):

    print("Début du chargement des données")

    # 1. Préparation des ventes détaillées
    sales_to_load = sales_enriched.copy()

    # Conversion des dates au format SQLite
    sales_to_load["order_date"] = (
        sales_to_load["order_date"].dt.strftime("%Y-%m-%d")
    )

    # Sélection des colonnes autorisées
    country_columns = [
        "country_code", "country_name"
    ]

    sales_columns = [
        "order_id", "order_date", "book_id",
        "country_code", "channel_code",
        "quantity", "discount_rate", "book_name",
        "country_name", "channel_name",
        "price_gbp", "revenue_gbp", "revenue_eur"
    ]

    aggregate_columns = [
        "country_code", "country_name",
        "total_orders", "total_quantity",
        "total_revenue_gbp", "total_revenue_eur"
    ]

    # 2. Lecture du schéma SQL
    schema_sql = Path(schema_path).read_text(
        encoding="utf-8"
    )

    # 3. Connexion à la base finale
    with closing(sqlite3.connect(db_path)) as conn:

        # Activation des clés étrangères
        conn.execute("PRAGMA foreign_keys = ON")

        # Création des tables
        conn.executescript(schema_sql)

        print("Création des tables : OK")

        # Transaction pour sécuriser le chargement
        with conn:

            # Suppression des anciennes données
            conn.execute("DELETE FROM sales_by_country")
            conn.execute("DELETE FROM sales_enriched")
            conn.execute("DELETE FROM countries")

            # Chargement des pays
            conn.executemany(
                """
                INSERT INTO countries
                (country_code, country_name)
                VALUES (?, ?)
                """,
                countries_clean[country_columns].itertuples(
                    index=False, name=None
                )
            )

            print("Chargement des pays : OK")

            # Chargement des ventes détaillées
            conn.executemany(
                """
                INSERT INTO sales_enriched (
                    order_id, order_date, book_id,
                    country_code, channel_code,
                    quantity, discount_rate, book_name,
                    country_name, channel_name,
                    price_gbp, revenue_gbp, revenue_eur
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                sales_to_load[sales_columns].itertuples(
                    index=False, name=None
                )
            )

            print("Chargement des ventes détaillées : OK")

            # Chargement des ventes agrégées
            conn.executemany(
                """
                INSERT INTO sales_by_country (
                    country_code, country_name,
                    total_orders, total_quantity,
                    total_revenue_gbp, total_revenue_eur
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                sales_by_country[aggregate_columns].itertuples(
                    index=False, name=None
                )
            )

            print("Chargement des ventes agrégées : OK")

            # 4. Contrôle des clés étrangères
            errors = conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            if errors:
                raise ValueError("Erreurs de clés étrangères")

            print("Contrôle des clés étrangères : OK")

    print("\nChargement terminé avec succès")
    print("Base finale :", db_path)


def validate_database(db_path, countries_clean,
                      sales_enriched, sales_by_country):

    print("Début de la validation de la base finale")

    # Connexion à la base en lecture seule
    with closing(sqlite3.connect(
        f"{Path(db_path).resolve().as_uri()}?mode=ro",
        uri=True
    )) as conn:

        # 1. Contrôle de l'intégrité technique
        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise ValueError("Base de données non intègre")

        print("Intégrité de la base : OK")

        # 2. Contrôle des clés étrangères
        errors = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if errors:
            raise ValueError("Erreurs de clés étrangères")

        print("Intégrité référentielle : OK")

        # 3. Vérification du nombre de lignes
        expected_counts = {
            "countries": len(countries_clean),
            "sales_enriched": len(sales_enriched),
            "sales_by_country": len(sales_by_country)
        }

        for table, expected in expected_counts.items():

            count = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            if count != expected:
                raise ValueError(
                    f"Nombre de lignes incorrect : {table}"
                )

            print(f"{table} : {count} lignes - OK")

        # 4. Contrôle des colonnes personnelles
        personal_columns = [
            "customer_first_name",
            "customer_last_name"
        ]

        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """).fetchall()

        for (table,) in tables:

            columns = conn.execute(
                f"PRAGMA table_info({table})"
            ).fetchall()

            column_names = [
                column[1] for column in columns
            ]

            for column in personal_columns:

                if column in column_names:
                    raise ValueError(
                        f"Colonne personnelle détectée : {column}"
                    )

        print("Absence des noms et prénoms : OK")

        # 5. Comparaison des ventes agrégées
        stored_sales = pd.read_sql_query("""
            SELECT *
            FROM sales_by_country
            ORDER BY country_code
        """, conn)

        pd.testing.assert_frame_equal(
            stored_sales,
            sales_by_country.sort_values(
                "country_code"
            ).reset_index(drop=True),
            check_dtype=False,
            rtol=0,
            atol=0.000001
        )

        print("Correspondance avec Pandas : OK")

    print("\nValidation de la base finale réussie")
    print("Tous les contrôles sont validés")

    return True


def main():

    print("====================================")
    print("DEBUT DU PIPELINE ETL BOOKWORLD")
    print("====================================")

    # ======================================
    # PHASE 1 : EXTRACTION
    # ======================================

    print("\n--- PHASE 1 : EXTRACTION ---\n")

    sales = extract_csv(
        CSV_PATH
    )

    countries, channels, category_rules = extract_sqlite(
        DB_PATH
    )

    books_df = extract_books(
        BOOKS_URL
    )

    exchange_rate, exchange_date = extract_exchange_rate()

    print("\nPhase d'extraction terminée avec succès")

    # ======================================
    # PHASE 2 : TRANSFORMATION
    # ======================================

    print("\n--- PHASE 2 : TRANSFORMATION ---\n")

    # Nettoyage des ventes
    sales_clean = clean_sales(sales)

    # Enrichissement des ventes
    sales_enriched = enrich_sales(
        sales_clean, countries, channels, books_df
    )

    # Calcul du chiffre d'affaires
    sales_enriched = calculate_revenue(
        sales_enriched, exchange_rate
    )

    # Agrégation des ventes par pays
    sales_by_country = aggregate_sales(sales_enriched)

    # Validation des résultats
    validate_results(sales_enriched, sales_by_country)

    # Préparation du référentiel pays final
    countries_clean = countries[
        ["country_code", "country_name"]
    ].copy()

    # Ajout du pays manquant NL si nécessaire
    if "NL" not in countries_clean["country_code"].values:

        missing_country = pd.DataFrame({
            "country_code": ["NL"],
            "country_name": ["Netherlands"]
        })

        countries_clean = pd.concat(
            [countries_clean, missing_country],
            ignore_index=True
        )

    print("\nPhase de transformation terminée avec succès")

    # ======================================
    # PHASE 3 : CHARGEMENT
    # ======================================

    print("\n--- PHASE 3 : CHARGEMENT ---\n")

    # Chargement des données dans SQLite
    load_data(
        countries_clean,
        sales_enriched,
        sales_by_country,
        SCHEMA_PATH,
        FINAL_DB_PATH
    )

    # Validation de la base finale
    validate_database(
        FINAL_DB_PATH,
        countries_clean,
        sales_enriched,
        sales_by_country
    )

    print("\nPhase de chargement terminée avec succès")

    # ======================================
    # FIN DU PIPELINE
    # ======================================

    print("\n====================================")
    print("PIPELINE ETL TERMINE AVEC SUCCES")
    print("====================================")

    return countries_clean, sales_enriched, sales_by_country


if __name__ == "__main__":

    countries_clean, sales_enriched, sales_by_country = main()

    print("\nVentes agrégées par pays :")
    print(sales_by_country.round(2).to_string(index=False))

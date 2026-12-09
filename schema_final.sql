
-- ==========================================
-- PROJET BOOKWORLD
-- SCHEMA DE LA BASE DE DONNEES FINALE
-- ==========================================

-- Activation des contraintes de clés étrangères
PRAGMA foreign_keys = ON;


-- ==========================================
-- 1. TABLE DES PAYS
-- ==========================================

CREATE TABLE IF NOT EXISTS countries (

    country_code TEXT PRIMARY KEY NOT NULL,
    country_name TEXT NOT NULL

);


-- ==========================================
-- 2. TABLE DES VENTES DETAILLEES
-- ==========================================

CREATE TABLE IF NOT EXISTS sales_enriched (

    order_id TEXT PRIMARY KEY NOT NULL,
    order_date TEXT NOT NULL,
    book_id TEXT NOT NULL,
    country_code TEXT NOT NULL,
    channel_code TEXT NOT NULL,

    quantity INTEGER NOT NULL
        CHECK (quantity > 0),

    discount_rate REAL NOT NULL
        CHECK (discount_rate BETWEEN 0 AND 1),

    book_name TEXT NOT NULL,
    country_name TEXT NOT NULL,
    channel_name TEXT NOT NULL,

    price_gbp REAL NOT NULL
        CHECK (price_gbp > 0),

    revenue_gbp REAL NOT NULL
        CHECK (revenue_gbp >= 0),

    revenue_eur REAL NOT NULL
        CHECK (revenue_eur >= 0),

    FOREIGN KEY (country_code)
        REFERENCES countries(country_code)

);


-- ==========================================
-- 3. TABLE DES VENTES AGREGEES PAR PAYS
-- ==========================================

CREATE TABLE IF NOT EXISTS sales_by_country (

    country_code TEXT PRIMARY KEY NOT NULL,
    country_name TEXT NOT NULL,

    total_orders INTEGER NOT NULL
        CHECK (total_orders >= 0),

    total_quantity INTEGER NOT NULL
        CHECK (total_quantity >= 0),

    total_revenue_gbp REAL NOT NULL
        CHECK (total_revenue_gbp >= 0),

    total_revenue_eur REAL NOT NULL
        CHECK (total_revenue_eur >= 0),

    FOREIGN KEY (country_code)
        REFERENCES countries(country_code)

);

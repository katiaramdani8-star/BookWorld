
-- ==========================================
-- PROJET BOOKWORLD
-- REQUETES SQL D'EXTRACTION ET DE FILTRAGE
-- ==========================================


-- 1. Identification des tables disponibles

SELECT name
FROM sqlite_master
WHERE type = 'table';


-- 2. Extraction du référentiel des pays
-- Permet d'enrichir les ventes avec les noms des pays

SELECT *
FROM countries;


-- 3. Sélection des pays actifs
-- Utilisation de la clause WHERE pour filtrer les données

SELECT country_code, country_name
FROM countries
WHERE is_active = 1;


-- 4. Extraction des canaux de vente
-- Permet d'identifier les différents canaux de distribution

SELECT *
FROM channels;


-- 5. Extraction des règles métier des catégories
-- Permet de consulter les informations de référence

SELECT *
FROM category_rules;

# Projet de fouille de données — Analyse des vêtements vendus en ligne

## Objectif du projet

Analyse exploratoire et comparative des prix et des promotions des vêtements pour femme, à partir de données collectées par web scraping auprès de quatre enseignes : C&A, Bonprix, Promod et Pimkie.

Le projet adopte une organisation modulaire afin de faciliter la réutilisation du code, la reproductibilité des analyses et l'automatisation des traitements.

## Données

Le jeu de données initial, collecté le 27 octobre 2026, contient 6 079 observations avant nettoyage et 6 077 après suppression des doublons, réparties sur six catégories de vêtements :

- Jeans
- Pantalons
- Jupes
- Vestes
- Chemises/Blouses
- T-shirts

Chaque observation correspond à une variante de couleur d'un modèle.

## Organisation du projet

| Fichier | Description |
|---|---|
| `categories.ipynb` | Notebook original de collecte des données |
| `data_analysis.ipynb` | Analyse exploratoire, visualisations et interprétation des résultats statistiques |
| `ca_products.csv` | Données C&A |
| `bonprix_products.csv` | Données Bonprix |
| `promod_products.csv` | Données Promod |
| `pimkie_products.csv` | Données Pimkie |
| `config.toml` | Configuration des chemins, URLs et paramètres |
| `src/clothing_pipeline/config.py` | Chargement de la configuration |
| `src/clothing_pipeline/scraping.py` | Fonctions réutilisables de collecte |
| `src/clothing_pipeline/ingest.py` | Fonctions d'ingestion des données |
| `src/clothing_pipeline/validate.py` | Schémas de validation des données brutes et finales avec Pandera |
| `src/clothing_pipeline/transform.py` | Nettoyage, normalisation et traitement des matières |
| `src/clothing_pipeline/pipeline.py` | Orchestration du pipeline de données |
| `src/clothing_pipeline/kpis.py` | Calcul des indicateurs |
| `src/clothing_pipeline/analysis.py` | Fonctions d'analyses statistiques |
| `data/frozen/` | Copies datées des données originales |
| `data/raw/` | Données brutes des futures collectes live |
| `data/processed/` | Données finales générées par le pipeline |
| `tests/` | Tests unitaires |
| `tests/test_ingest.py` | Tests des fonctions d'ingestion |
| `tests/test_validate.py` | Tests de validation des données |
| `pyproject.toml` | Configuration et dépendances du projet |
| `uv.lock` | Versions des dépendances |
| `requirements.txt` | Liste initiale des dépendances |
| `README.txt` | Documentation détaillée du projet |

## Installation

Le projet a été testé avec Python 3.14.5.

Cloner le dépôt :

```bash
git clone https://github.com/janajamalll/Projet-Fouille-de-donnees.git
cd Projet-Fouille-de-donnees
```

Installer les dépendances avec uv :

```bash
uv sync
```

## Collecte des données

La collecte repose sur différentes méthodes de web scraping utilisant Requests, BeautifulSoup, des API et Selenium.

Le notebook `categories.ipynb` conserve la méthodologie originale de collecte. Les fonctions de scraping ont été regroupées dans le module `scraping.py` afin de permettre leur réutilisation indépendamment du notebook.

Une connexion Internet et Google Chrome sont nécessaires pour la collecte complète.

### Vérification du scraping

Les quatre fonctions de collecte ont été testées le 11 décembre 2026 sur la catégorie Jupes.

| Enseigne | Variantes collectées | Durée |
|---|---:|---:|
| C&A | 91 | 4,09 min |
| Bonprix | 136 | 1,95 min |
| Promod | 85 | 6,53 min |
| Pimkie | 39 | 3,28 min |
| **Total** | **351** | **15,85 min** |

Les quatre fonctions ont retourné des données comportant les 12 colonnes attendues. Une erreur de connexion non bloquante a été rencontrée lors de la collecte Promod.

La durée de la collecte complète et la faisabilité de son automatisation sur GitHub Actions restent à vérifier.

## Ingestion des données

Le module `ingest.py` propose trois modes d'ingestion :

| Mode | Description |
|---|---|
| `live` | Collecte de nouvelles données à partir des quatre sites |
| `frozen` | Chargement de l'ensemble des données sauvegardées |
| `simulation` | Chargement progressif des données par lots pour simuler des collectes régulières |

### Limites de la collecte live

La vérification des fichiers `robots.txt` a révélé certaines restrictions concernant les URL utilisées par nos fonctions de scraping, notamment l'API de Bonprix et certaines URL filtrées de Pimkie. Les permissions de collecte de C&A n'ont pas pu être confirmées.

La collecte live est donc désactivée par défaut dans `config.toml` afin de respecter ces restrictions. Les fonctions de scraping restent disponibles dans le projet.

La désactivation du scraping est contrôlée par le paramètre `live_enabled = false` dans le fichier `config.toml`. La fonction `load_live()` du module `ingest.py` vérifie ce paramètre avant toute requête et interrompt l'exécution si la collecte live est désactivée. Le test unitaire `test_live_disabled()` permet de vérifier ce comportement. Les fonctions de scraping sont ainsi conservées sans effectuer de nouvelles requêtes vers les sites.

### Simulation des collectes

Les 6 079 observations initiales sont réparties en sept lots contenant chacun des données des quatre enseignes.

| Lot | Nombre d'observations |
|---|---:|
| 1 | 867 |
| 2 | 869 |
| 3 | 868 |
| 4 | 868 |
| 5 | 868 |
| 6 | 869 |
| 7 | 870 |
| Total | 6 079 |

Cette segmentation permet de simuler des collectes régulières sans effectuer de nouvelles requêtes vers les sites. Les dates de collecte originales sont conservées.

Les tests vérifient que la recomposition des sept lots reproduit exactement les données initiales.

## Description des données

| Colonne | Description |
|---|---|
| `enseigne` | Nom de l'enseigne |
| `categorie` | Catégorie du vêtement |
| `nom_produit` | Nom du produit |
| `prix_actuel` | Prix actuel en euros |
| `prix_initial` | Prix initial en euros |
| `promotion` | Présence d'une promotion |
| `taux_reduction` | Pourcentage de réduction |
| `matiere` | Composition textile |
| `couleur` | Couleur du produit |
| `tailles_disponibles` | Tailles disponibles |
| `url_produit` | URL du produit |
| `date_collecte` | Date de collecte |

## Nettoyage et transformation

Les fonctions de transformation sont regroupées dans `transform.py` :

- Suppression des doublons.
- Normalisation des dates.
- Conversion des tailles disponibles en listes.
- Normalisation des compositions textiles.
- Extraction de la matière dominante et de son pourcentage.
- Harmonisation des noms des matières.


## Pipeline de données

Le module `pipeline.py` permet d'exécuter l'ensemble du processus de traitement des données avec une seule commande.

### Étapes du pipeline

```text
Ingestion → Validation brute → Transformation → Intégration → Validation finale → Sauvegarde
```

Les données brutes et finales sont validées avec Pandera. Le dataset final est sauvegardé au format Parquet dans `data/processed/clothing_products.parquet`.

### Exécution en mode frozen

```bash
uv run python -m src.clothing_pipeline.pipeline --source frozen
```

Ce mode traite l'ensemble des données originales sans connexion aux sites et produit un dataset de 6 077 observations et 14 colonnes.

### Exécution en mode simulation

```bash
uv run python -m src.clothing_pipeline.pipeline --source simulation --batch 1
```

Le numéro du lot varie de 1 à 7. Chaque exécution intègre les nouvelles observations aux données déjà traitées.

Pour démarrer une nouvelle simulation, il faut partir d'un dossier `processed` ne contenant pas de dataset déjà généré.

### Idempotence

Le pipeline évite les doublons en utilisant une clé composée de l'enseigne, de la catégorie, de l'URL du produit, de la couleur et de la date de collecte.

La réexécution d'un même lot ne modifie pas le contenu du dataset dans les conditions testées. Les vérifications effectuées confirment également que l'intégration des sept lots produit exactement les mêmes données que l'exécution en mode frozen.

Les dates de collecte originales sont conservées. Les collectes simulées ne représentent pas de nouvelles observations réelles des sites.



## Indicateurs et analyses statistiques

### KPI

Les indicateurs sont calculés à partir des fonctions définies dans `kpis.py` :

- Prix moyen des vêtements.
- Taux de promotion.
- Réduction moyenne des produits en promotion.

### Analyses statistiques

Les fonctions statistiques sont regroupées dans `analysis.py` :

- Corrélation de Pearson.
- Test du Khi-deux.
- Test de Kruskal-Wallis.
- Régression linéaire multiple.

Le notebook `data_analysis.ipynb` réutilise les fonctions de transformation, de calcul des indicateurs et d'analyses statistiques, tout en conservant les visualisations et les interprétations initiales.

### Exécution de l'analyse

Ouvrir `data_analysis.ipynb` dans VS Code, sélectionner le kernel de l'environnement `.venv` et exécuter les cellules dans l'ordre.

Les quatre fichiers CSV initiaux sont disponibles dans le dépôt. Il n'est donc pas nécessaire de refaire la collecte pour reproduire les analyses.

## Tests et qualité du code

Le projet contient 37 tests unitaires couvrant les transformations, les KPI, les analyses statistiques, l'ingestion et la validation des données


Exécuter les tests :

```bash
uv run python -m pytest
```

Vérifier la qualité du code :

```bash
uv run ruff check
```

Vérifier le formatage :

```bash
uv run ruff format --check
```

## Documentation

Le fichier `README.txt` présente en détail la méthodologie initiale, les étapes de collecte, les traitements, les résultats et les limites du projet.

## Auteurs

Jana AL JAMAL, Yousra BENYAHIA
# Projet de fouille de données — Analyse des vêtements vendus en ligne

## Objectif du projet

Analyse exploratoire et comparative des prix et des promotions des vêtements pour femme, à partir de données collectées par web scraping auprès de quatre enseignes : C&A, Bonprix, Promod et Pimkie.

## Données

Le jeu de données contient 6 079 observations avant nettoyage et 6 077 après suppression des doublons, réparties sur six catégories de vêtements :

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
| `categories.ipynb` | Collecte des données par web scraping |
| `data_analysis.ipynb` | Nettoyage, analyse exploratoire et tests statistiques |
| `ca_products.csv` | Données C&A |
| `bonprix_products.csv` | Données Bonprix |
| `promod_products.csv` | Données Promod |
| `pimkie_products.csv` | Données Pimkie |
| `config.toml` | Configuration des chemins, URLs et paramètres |
| `src/clothing_pipeline/config.py` | Chargement de la configuration |
| `src/clothing_pipeline/transform.py` | Fonctions de nettoyage |
| `src/clothing_pipeline/kpis.py` | Calcul des indicateurs |
| `src/clothing_pipeline/scraping.py` | Fonctions réutilisables de collecte |
| `tests/` | Tests unitaires |
| `pyproject.toml` | Dépendances du projet |
| `uv.lock` | Versions des dépendances |
| `requirements.txt` | Liste initiale des dépendances |
| `README.txt` | Documentation détaillée du projet |

## Méthodes utilisées

- Web scraping : Requests, BeautifulSoup, API et Selenium.
- Nettoyage et harmonisation des données.
- Analyse exploratoire des prix, promotions, matières et tailles.
- Visualisations statistiques.
- Corrélation de Pearson.
- Test du Chi-deux.
- Test de Kruskal-Wallis.
- Régression linéaire multiple.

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

## Exécution

### Analyse des données

Ouvrir `data_analysis.ipynb` dans VS Code, sélectionner le kernel de l'environnement `.venv` et exécuter les cellules dans l'ordre.

Les quatre fichiers CSV nécessaires sont déjà disponibles dans le dépôt. Il n'est donc pas nécessaire de refaire la collecte.

### Collecte des données

Le notebook `categories.ipynb` contient le code original de collecte. Une connexion Internet et Google Chrome sont nécessaires.

Les fonctions de scraping ont également été regroupées dans `scraping.py`. Cette version n'a pas encore été testée sur les sites en direct.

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

## Indicateurs

- Prix moyen des vêtements.
- Taux de promotion.
- Réduction moyenne des produits en promotion.

## Tests

Exécuter les tests unitaires :

```bash
uv run python -m pytest
```

Les six tests vérifient la suppression des doublons, la normalisation des dates, la conversion des tailles et le calcul des trois indicateurs.

Vérifier la qualité du code :

```bash
uv run ruff check
```

## Documentation

Le fichier `README.txt` présente en détail la méthodologie, les étapes de collecte, les traitements, les résultats et les limites du projet.

## Auteurs

Jana AL JAMAL, Yousra BENYAHIA
# Projet de fouille de données — Analyse des vêtements vendus en ligne

## Objectif du projet

Analyse exploratoire et comparative des prix et des promotions des vêtements pour femme, à partir de données collectées par web scraping auprès de quatre enseignes : C&A, Bonprix, Promod et Pimkie.

## Données

Le jeu de données contient 6 077 observations, réparties sur six catégories de vêtements :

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
| `requirements.txt` | Bibliothèques nécessaires |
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

## Installation et exécution

Installer les dépendances :

```bash
pip install -r requirements.txt
```

Pour reproduire la collecte des données, ouvrir et exécuter `categories.ipynb`. Une connexion Internet et Google Chrome sont nécessaires.

Pour reproduire uniquement l'analyse, ouvrir `data_analysis.ipynb` et exécuter les cellules dans l'ordre. Les quatre fichiers CSV nécessaires sont déjà disponibles dans le dépôt.

## Documentation

Le fichier `README.txt` présente en détail la méthodologie, les étapes de collecte, les traitements, les résultats et les limites du projet.

## Auteurs

Jana AL JAMAL, Yousra BENYAHIA
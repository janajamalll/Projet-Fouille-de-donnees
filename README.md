# Projet de fouille de données — Analyse des vêtements vendus en ligne
![tests](https://github.com/janajamalll/Projet-Fouille-de-donnees/actions/workflows/tests.yml/badge.svg)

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
| `src/clothing_pipeline/refresh.py` | Automatisation du rafraîchissement quotidien des données simulées |
| `src/clothing_pipeline/kpis.py` | Calcul des quatre KPI |
| `src/clothing_pipeline/analysis.py` | Fonctions d'analyses statistiques |
| `data/frozen/` | Copies datées des données originales |
| `data/raw/` | Données brutes des futures collectes live |
| `data/processed/` | Données finales générées par le pipeline |
| `tests/` | Tests unitaires et tests d'intégration |
| `tests/test_ingest.py` | Tests des fonctions d'ingestion |
| `tests/test_validate.py` | Tests de validation des données |
| `tests/test_pipeline.py` | Tests d'intégration du pipeline de données |
| `tests/test_refresh.py` | Tests du rafraîchissement automatique |
| `tests/test_kpis.py` | Tests unitaires des quatre KPI |
| `.github/workflows/tests.yml` | Vérification automatique du code et exécution des tests avec GitHub Actions |
| `.github/workflows/refresh.yml` | Planification et exécution automatique du pipeline avec GitHub Actions |
| `pyproject.toml` | Configuration et dépendances du projet |
| `uv.lock` | Versions des dépendances |
| `requirements.txt` | Liste initiale des dépendances |
| `README.txt` | Documentation détaillée du projet |

## Installation

Le projet a été testé avec Python 3.14.5 et Python 3.12.16.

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

La désactivation du scraping est contrôlée par le paramètre `live_enabled = false` dans le fichier `config.toml`. La fonction `load_live()` du module `ingest.py` vérifie ce paramètre avant toute requête et interrompt l'exécution si la collecte live est désactivée.

Le test unitaire `test_live_disabled()` permet de vérifier ce comportement. Les fonctions de scraping sont ainsi conservées sans effectuer de nouvelles requêtes vers les sites.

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
| **Total** | **6 079** |

Cette segmentation permet de simuler des collectes régulières sans effectuer de nouvelles requêtes vers les sites. Les dates de collecte originales sont conservées.

Les tests vérifient que la recomposition des sept lots reproduit exactement les données initiales.

## Description des données

### Données brutes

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

### Données finales

Après transformation, deux colonnes supplémentaires sont ajoutées :

| Colonne | Description |
|---|---|
| `matiere_dominante` | Matière textile dominante du produit |
| `pourcentage_matiere_dominante` | Pourcentage de la matière dominante |

Le dataset final contient ainsi 6 077 observations et 14 colonnes.

## Validation des données

La validation des données est réalisée avec la bibliothèque Pandera dans le module `validate.py`.

Deux schémas de validation sont définis :

- `RAW_SCHEMA` : validation des données brutes avant transformation.
- `FINAL_SCHEMA` : validation des données finales après transformation et intégration.

### Validation des données brutes

La fonction `validate_raw()` vérifie notamment :

- La présence des 12 colonnes attendues.
- La conformité des types de données.
- L'appartenance des enseignes et des catégories aux valeurs autorisées.
- L'absence de prix négatifs.
- La présence de taux de réduction compris entre 0 et 100 lorsqu'ils sont renseignés.
- La validité du format des URL et des dates de collecte.
- L'absence de valeurs manquantes dans les colonnes obligatoires.

Certaines colonnes, notamment le prix initial, le taux de réduction et la matière, peuvent contenir des valeurs manquantes.

### Validation des données finales

La fonction `validate_final()` vérifie notamment :

- La présence des 14 colonnes attendues, sans colonnes supplémentaires.
- La conversion des dates dans un type datetime.
- La représentation des tailles disponibles sous forme de listes.
- La conformité des pourcentages de matière dominante, compris entre 0 et 100 lorsqu'ils sont renseignés.
- L'absence de doublons selon la clé d'unicité.
- L'absence de valeurs manquantes dans les colonnes constituant cette clé.

Les deux fonctions utilisent le paramètre `lazy=True` de Pandera afin de regrouper les erreurs de validation.

En cas de données invalides, le pipeline interrompt son exécution avant la sauvegarde du dataset final.

## Nettoyage et transformation

Les fonctions de transformation sont regroupées dans `transform.py` :

- Suppression des doublons.
- Normalisation des dates.
- Conversion des tailles disponibles en listes, suppression des tailles vides et des doublons.
- Normalisation des compositions textiles.
- Extraction de la matière dominante et de son pourcentage.
- Harmonisation des noms des matières.

## Pipeline de données

Le module `pipeline.py` permet d'exécuter l'ensemble du processus de traitement des données avec une seule commande.

### Étapes du pipeline

```text
Ingestion → Validation brute → Transformation → Intégration → Validation finale → Sauvegarde
```

Les données brutes et finales sont validées avec Pandera. Le dataset final est sauvegardé au format Parquet dans :

```text
data/processed/clothing_products.parquet
```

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

Pour exécuter l'ensemble de la simulation sous PowerShell :

```powershell
foreach ($batch in 1..7) {
    uv run python -m src.clothing_pipeline.pipeline --source simulation --batch $batch
}
```

Pour démarrer une nouvelle simulation, il faut partir d'un dossier `processed` ne contenant pas de dataset déjà généré.

Après l'intégration des sept lots, le dataset final contient 6 077 observations et 14 colonnes.

### Idempotence

Le pipeline évite les doublons en utilisant une clé composée des colonnes suivantes :

- `enseigne`
- `categorie`
- `url_produit`
- `couleur`
- `date_collecte`

La réexécution du pipeline en mode frozen ou d'un même lot en mode simulation ne modifie pas le contenu du dataset dans les conditions testées.

Les tests d'intégration confirment également que l'intégration des sept lots produit exactement les mêmes données que l'exécution en mode frozen, indépendamment de l'ordre des observations.

Les dates de collecte originales sont conservées. Les collectes simulées ne représentent pas de nouvelles observations réelles des sites.


## Automatisation du pipeline

### Intégration continue (CI)

Le workflow GitHub Actions `tests.yml` se déclenche automatiquement à chaque push et pull request.

Il exécute sur Linux :

- L'installation des dépendances avec `uv sync --locked`.
- La vérification du code avec Ruff.
- La vérification du formatage.
- L'ensemble des tests automatisés avec pytest.

Une erreur volontaire a permis de vérifier que la CI détecte les régressions avant la fusion dans main.

La gestion et le masquage des secrets GitHub Actions ont également été vérifiés avec une clé fictive. Aucune clé API réelle n'est nécessaire pour le rafraîchissement simulé.

Les résultats sont consultables dans l'onglet Actions du dépôt GitHub.

Le module `refresh.py` permet d'automatiser l'intégration progressive des données simulées sans avoir à préciser manuellement le numéro du lot.

### Rafraîchissement automatique

À chaque exécution, le module récupère le numéro du dernier lot intégré et sélectionne automatiquement le suivant.

Une seule intégration est autorisée par jour, selon la date UTC. Une fois les sept lots intégrés, le programme s'arrête sans modifier les données.

La collecte live reste désactivée en raison des restrictions identifiées sur les sites. L'automatisation repose donc uniquement sur les données sauvegardées.

### Suivi des mises à jour

Le fichier `data/processed/refresh_state.json` contient deux informations :

- `last_batch` : numéro du dernier lot intégré avec succès.
- `last_refresh` : date et heure de la dernière intégration en UTC.

Ce fichier est mis à jour uniquement lorsque le pipeline s'est exécuté avec succès. En cas d'échec, le dernier lot intégré reste inchangé.

La présence du fichier Parquet et du fichier JSON est également vérifiée afin d'éviter une reprise incorrecte de la simulation.

Les dates de collecte originales des produits restent inchangées.

### Planification avec GitHub Actions

Le workflow `.github/workflows/refresh.yml` est configuré pour exécuter automatiquement le rafraîchissement chaque jour à 05h17 UTC.

Il peut également être lancé manuellement depuis l'onglet Actions du dépôt GitHub, en sélectionnant le workflow `refresh data`.

Le workflow installe les dépendances à partir du fichier `uv.lock`, exécute le rafraîchissement et enregistre les fichiers suivants dans le dépôt :

- `data/processed/clothing_products.parquet`
- `data/processed/refresh_state.json`

Ces deux fichiers sont conservés dans Git afin de retrouver les données et l'état de la simulation lors de l'exécution suivante.

Un commit automatique est créé uniquement lorsque les fichiers ont été modifiés. Les exécutions simultanées du workflow sont évitées grâce au paramètre `concurrency`.

### Exécution locale

Le rafraîchissement peut également être lancé avec la commande :

`uv run python -m src.clothing_pipeline.refresh`

Pour démarrer une nouvelle simulation, les deux fichiers générés doivent être absents du dossier `data/processed/`.

Il ne faut pas mélanger les exécutions manuelles du pipeline en mode frozen ou simulation avec le rafraîchissement automatique dans le même dossier, afin de conserver un état cohérent.

### Progression de la simulation

| Lot intégré | Nombre cumulé d'observations après nettoyage |
|---|---:|
| 1 | 867 |
| 2 | 1 736 |
| 3 | 2 602 |
| 4 | 3 470 |
| 5 | 4 338 |
| 6 | 5 207 |
| 7 | 6 077 |

Ces résultats ont été vérifiés localement. Après l'intégration des sept lots, aucune nouvelle observation simulée n'est disponible.


## Indicateurs et analyses statistiques

### KPI

Les indicateurs sont calculés à partir des fonctions définies dans `src/clothing_pipeline/kpis.py`.

Chaque observation correspond à une variante de couleur d'un modèle de vêtement.

| Indicateur | Fonction | Définition | Unité | Exclusions |
|---|---|---|---|---|
| Prix moyen | `average_price()` | Moyenne des prix actuels | € | Prix manquants |
| Prix médian | `median_price()` | Médiane des prix actuels | € | Prix manquants |
| Taux de promotion | `promotion_rate()` | Nombre de variantes en promotion divisé par le nombre de variantes dont le statut est connu, multiplié par 100 | % | Statuts de promotion manquants |
| Réduction moyenne | `average_discount()` | Moyenne des taux de réduction des variantes en promotion | % | Variantes hors promotion, statuts inconnus et taux de réduction manquants |

Les calculs des quatre indicateurs par enseigne et par catégorie ont également été vérifiés.

#### Période de calcul

Les indicateurs sont calculés sur les observations disponibles dans le dataset ou sur un sous-ensemble sélectionné par enseigne ou catégorie.

Les données originales correspondent à la collecte du 27 octobre 2026. Les rafraîchissements simulés ne constituent pas de nouvelles collectes réelles.

#### Gestion des valeurs manquantes

Lorsqu'aucune observation valide n'est disponible pour un indicateur, la fonction retourne `NaN`.

En l'absence de variantes en promotion, le taux de promotion est égal à 0 % si les statuts de promotion sont renseignés, tandis que la réduction moyenne n'est pas définie (`NaN`).

#### Résultats de référence

Les indicateurs ont été vérifiés sur le premier lot simulé et sur le dataset complet après nettoyage.

| Indicateur | Premier lot (867 observations) | Dataset complet (6 077 observations) |
|---|---:|---:|
| Prix moyen | 32,44 € | 28,85 € |
| Prix médian | 31,99 € | 25,99 € |
| Taux de promotion | 16,49 % | 28,98 % |
| Réduction moyenne | 39,67 % | 41,51 % |

#### Limites d'interprétation

Les premiers lots simulés ne sont pas nécessairement représentatifs de l'ensemble des données. Par exemple, le premier lot contient principalement des jeans (850 observations) et quelques pantalons (17 observations).

Les indicateurs évoluent donc au fur et à mesure de l'intégration des lots, sans que cela représente une évolution réelle des prix du marché.

Le prix médian complète le prix moyen en étant moins sensible aux valeurs extrêmes.

Les quatre indicateurs sont également intégrés dans le notebook `data_analysis.ipynb`.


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

Le projet contient 63 tests automatisés, dont 48 tests unitaires couvrant les transformations, les KPI, les analyses statistiques, l'ingestion et la validation des données, 8 tests d'intégration du pipeline et 7 tests du rafraîchissement automatique.

### Tests des KPI

Les 13 tests du fichier `tests/test_kpis.py` vérifient :

- Le calcul des quatre indicateurs.
- La gestion des valeurs manquantes.
- Le comportement sur des datasets vides.
- Le comportement lorsque toutes les valeurs sont manquantes.
- L'absence de produits en promotion.
- Le calcul de la médiane avec un nombre pair d'observations.

Pour exécuter uniquement les tests des KPI :

```bash
uv run python -m pytest tests/test_kpis.py -v
```

Résultat attendu : `13 passed`.


### Tests d'intégration

Les tests d'intégration sont regroupés dans le fichier `tests/test_pipeline.py`.

| Test | Objectif |
|---|---|
| `test_frozen_offline` | Vérifier l'exécution du pipeline en mode frozen sans accès réseau |
| `test_parquet_output` | Vérifier la génération et la lecture du fichier Parquet |
| `test_pipeline_idempotence[frozen]` | Vérifier l'idempotence du mode frozen |
| `test_pipeline_idempotence[simulation]` | Vérifier l'idempotence du mode simulation |
| `test_progressive_accumulation` | Vérifier l'accumulation progressive des sept lots sans doublons |
| `test_frozen_simulation_equality` | Vérifier l'égalité des datasets obtenus en modes frozen et simulation |
| `test_path_with_spaces_and_accents` | Vérifier la prise en charge des chemins contenant des espaces et des caractères accentués |
| `test_invalid_data_prevents_save` | Vérifier le rejet des données invalides sans sauvegarde du fichier final |

Les tests d'intégration utilisent des dossiers temporaires avec la fixture `tmp_path` de pytest afin de préserver les données originales.

La fixture `monkeypatch` permet de bloquer les connexions réseau pendant les tests d'intégration. Aucune collecte réelle n'est effectuée lors de ces tests.

Le test de rejet des données invalides introduit volontairement un prix négatif dans une copie temporaire des données. Il vérifie que Pandera déclenche une erreur de validation lors de l'appel à la fonction `run()` et qu'aucun fichier Parquet final n'est généré.


### Tests du rafraîchissement automatique

Les tests du rafraîchissement sont regroupés dans le fichier `tests/test_refresh.py`.

| Test | Objectif |
|---|---|
| `test_first_refresh` | Vérifier l'intégration automatique du premier lot |
| `test_same_day_refresh` | Vérifier l'absence de nouvelle intégration le même jour |
| `test_next_day_refresh` | Vérifier l'intégration du lot suivant |
| `test_all_batches_completed` | Vérifier l'intégration des sept lots et l'arrêt automatique |
| `test_failed_refresh` | Vérifier que l'état reste inchangé en cas d'échec du pipeline |
| `test_missing_state_file` | Détecter l'absence du fichier JSON |
| `test_missing_parquet_file` | Détecter l'absence du fichier Parquet |

Les tests utilisent des dossiers temporaires afin de ne pas modifier les données du projet.


### Exécution des tests

Exécuter l'ensemble des tests :

```bash
uv run python -m pytest -q
```

Résultat attendu :

```text
63 passed
```

Exécuter uniquement les tests d'intégration :

```bash
uv run python -m pytest tests/test_pipeline.py -v
```

Résultat attendu :

```text
8 passed
```

Exécuter uniquement les tests du rafraîchissement automatique :

```bash
uv run python -m pytest tests/test_refresh.py -v
```

Résultat attendu :

```text
7 passed
```

### Qualité du code

Vérifier la qualité du code avec Ruff :

```bash
uv run ruff check .
```

Résultat attendu :

```text
All checks passed!
```

Vérifier le formatage :

```bash
uv run ruff format --check
```

Les 63 tests automatisés passent avec succès et aucune erreur n'est détectée par `ruff check`.

## Documentation

Le fichier `README.txt` présente en détail la méthodologie initiale, les étapes de collecte, les traitements, les résultats et les limites du projet.

## TP6 — Monitoring et automatisation

### Objectif

Le TP6 permet de surveiller automatiquement la qualité,
la fraîcheur, la complétude et la distribution des données
produites par le pipeline.

### Contrôles de monitoring

| Contrôle | Description | Bloquant |
|---|---|---|
| Freshness | Vérification de la dernière actualisation avec un seuil de 48 heures | Oui |
| Completeness | Comparaison des observations attendues et présentes par enseigne | Oui |
| Data Quality | Validation Pandera, doublons et valeurs manquantes | Oui |
| Data Drift | Détection des changements de distribution | Non |

Une fois les sept lots intégrés, aucune nouvelle actualisation
n'est attendue. Le dépassement du seuil de fraîcheur ne constitue
donc plus une erreur.

Les valeurs manquantes autorisées par le schéma Pandera
ne constituent pas automatiquement des erreurs bloquantes.

### Détection du drift

Le module `drift.py` compare les distributions des données
de référence et du dernier lot intégré.

Les méthodes utilisées sont :

- Distance de Wasserstein normalisée pour les variables numériques.
- Distance de variation totale pour les variables catégorielles.
- Différence absolue de proportions pour les promotions.

Le seuil expérimental de détection est fixé à 0,1.

Le drift reste informatif et ne bloque pas le pipeline.
Les lots simulés proviennent de la même collecte réelle :
les différences observées ne représentent donc pas
nécessairement une évolution du marché.

### Exécution locale

```bash
uv run python -m src.clothing_pipeline.monitoring --check
```

La commande retourne un code de sortie 1 lorsqu'un contrôle
bloquant échoue, et 0 lorsque les contrôles sont validés.

### Rapports de monitoring

| Fichier | Description |
|---|---|
| `reports/monitoring.json` | Résultats structurés exploitables par Streamlit |
| `reports/monitoring.html` | Dashboard détaillé avec tableaux et visualisations |

Le rapport HTML peut être ouvert directement dans un navigateur.

### Résultats de référence

| Indicateur | Résultat |
|---|---|
| Observations attendues | 6 077 |
| Observations présentes | 6 077 |
| Lots intégrés | 7/7 |
| Doublons | 0 |
| Freshness | PASSED |
| Completeness | PASSED |
| Data Quality | PASSED |
| Variables avec drift | 3/5 |
| Contrôles bloquants en échec | 0 |

### Automatisation avec GitHub Actions

Le workflow `.github/workflows/refresh.yml` est configuré
pour exécuter les étapes suivantes :

1. Installation des dépendances verrouillées.
2. Rafraîchissement des données simulées.
3. Exécution automatique du monitoring.
4. Publication des rapports JSON et HTML comme artifacts.
5. Signalement des erreurs dans GitHub Actions.
6. Publication des données et du JSON uniquement en cas de succès.

Le workflow est planifié quotidiennement à 05h17 UTC
et peut également être déclenché manuellement.

Les rapports sont conservés pendant 14 jours dans les artifacts
GitHub Actions, y compris en cas d'échec du monitoring
lorsque les rapports ont pu être générés.

Le rapport HTML est exclu du suivi Git.
Le rapport JSON reste versionné pour son exploitation
dans l'application Streamlit.

Les notifications par e-mail dépendent des préférences
de notification GitHub.

### Tests automatisés

Le TP6 ajoute :

- 29 tests pour la détection du drift.
- 26 tests pour le monitoring.

Les tests couvrent notamment les données obsolètes,
les observations manquantes, les doublons, les prix invalides,
les valeurs manquantes et la génération des rapports.

```bash
uv run python -m pytest tests/test_monitoring.py -v
uv run python -m pytest tests/test_drift.py -v
uv run python -m pytest -q
```

Le projet contient 146 tests automatisés après
l'intégration des modules de drift et de monitoring.

### Fichiers du TP6

| Fichier | Rôle |
|---|---|
| `src/clothing_pipeline/monitoring.py` | Contrôles et génération des rapports |
| `src/clothing_pipeline/drift.py` | Détection du drift |
| `tests/test_monitoring.py` | Tests du monitoring |
| `tests/test_drift.py` | Tests du drift |
| `reports/monitoring.json` | Résultats du monitoring |
| `.github/workflows/refresh.yml` | Automatisation et alertes |


## Auteurs

Jana AL JAMAL, Yousra BENYAHIA

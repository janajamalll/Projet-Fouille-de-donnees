Analyse comparative des prix et des promotions des vêtements vendus en ligne

Ce projet a pour objectif de comparer les prix et les promotions de vêtements pour femme proposés par quatre enseignes : C&A, Bonprix, Promod et Pimkie.
Le projet est organisé en deux notebooks : 
Notebook de scraping/ collecte des données: categories.ipynb
Notebook d’analyse des données : data_analysis.ipynb

ÉTAPES Notebook 1 — Collecte des données
=============================================

Le notebook suit quatre grandes étapes :

1. Sélection des catégories communes aux quatre enseignes.

2. Exploration des catalogues et récupération des produits en utilisant la méthode adaptée à chaque site (HTML, API ou Selenium).

3. Collecte détaillée des informations produits : prix, promotions, matière, couleur, tailles, etc.

4. Contrôle et sauvegarde des données dans quatre fichiers CSV qui seront ensuite utilisés pour l'analyse.


1. SÉLECTION ET HARMONISATION DES CATÉGORIES
=============================================

1.1 Recherche des catégories
----------------------------

Nous partons de 10 catégories de vêtements pour femme :

- Robes
- Jeans
- Pantalons
- Jupes
- Vestes
- Pulls/Gilets
- Chemises/Blouses
- T-shirts/Tops
- Shorts/Bermudas
- Manteaux

Le dictionnaire category_keywords associe chaque catégorie à plusieurs mots-clés possibles. Par exemple, la catégorie Chemises/Blouses peut être recherchée avec "chemise", "chemisier" ou "blouse".

Avec requests et BeautifulSoup, le code récupère les liens <a> présents sur les sites et recherche ceux qui contiennent ces mots-clés. Les liens liés aux collections homme, enfant ou bébé sont exclus.

Une URL est ensuite définie pour chaque catégorie et chaque enseigne dans category_urls. Deux contrôles sont effectués :

- le code HTTP permet de vérifier que la page est accessible ;
- le titre HTML permet de vérifier que la page correspond bien au type de vêtement recherché.


1.2 Catégories retenues
-----------------------

Après vérification des 10 catégories candidates, six catégories suffisamment identifiables et comparables sur les quatre sites sont retenues :

- Jeans
- Pantalons
- Jupes
- Vestes
- Chemises/Blouses
- T-shirts

Les enseignes n'utilisent pas toujours exactement les mêmes noms pour leurs catégories. Pour pouvoir les comparer, les différentes appellations sont harmonisées sous un même nom dans le dataset.

Par exemple :

- Jeans, Jean → Jeans
- Pantalons, Pantalon → Pantalons
- Jupes, Jupe → Jupes
- Chemisiers, Chemises / Blouses → Chemises/Blouses

Pour les T-shirts, certains sites les regroupent avec les tops ou les hauts. Lorsque cela est possible, une page ou un filtre plus précis est utilisé pour ne conserver que les T-shirts. Par exemple, l'URL Pimkie permet d'appliquer un filtre correspondant à la famille " T-Shirt ".

Les six catégories finales sont stockées dans selected_categories.


2. EXPLORATION TECHNIQUE DES CATALOGUES
========================================

Avant de lancer la collecte détaillée, cette partie sert à comprendre comment les produits sont chargés sur chaque site et comment parcourir l'ensemble du catalogue. Une première collecte des produits est donc déjà réalisée dans cette partie : selon l'enseigne, le code récupère les modèles, les identifiants ou les URLs des produits. Les informations détaillées de chaque produit seront ensuite extraites dans la partie 4.


2.1 Promod — HTML et sections
-----------------------------

Chez Promod, les liens vers les produits sont directement présents dans le HTML.

get_promod_product_links(url) :

- envoie une requête vers la page ;
- analyse son HTML avec BeautifulSoup ;
- recherche les URLs correspondant aux fiches produits.
- retourne la liste des URLs des produits trouvés sur la page.

get_promod_products(category_url) :

- appelle la fonction précédente pour les différentes sections (?section=1, ?section=2, etc.) ;
- rassemble les URLs dans un set pour supprimer les doublons ;
- arrête la pagination lorsqu'une nouvelle section n'apporte plus de produit.
- retourne la liste des URLs uniques des produits récupérés pour la catégorie.


2.2 Pimkie — Selenium et pagination
-----------------------------------

Chez Pimkie, les produits sont chargés dynamiquement dans le navigateur. Une simple requête requests ne permet donc pas de récupérer correctement tout le catalogue.

get_pimkie_products(category_url) utilise Selenium pour :

- ouvrir successivement les pages d'une catégorie ;
- attendre le chargement des produits ;
- rechercher les cartes article[data-id="card-product"] ;
- récupérer leur data-product-id.

Les identifiants sont stockés dans un set pour éviter les doublons. Une page Pimkie pouvant contenir jusqu'à 40 produits, la pagination s'arrête lorsqu'une page en contient moins de 40.
La fonction retourne la liste des identifiants uniques des produits récupérés pour la catégorie.


2.3 C&A — API
-------------

Chez C&A, les produits sont chargés par une API utilisée par le site. L'observation des requêtes du catalogue permet d'identifier cette API ainsi que les ipimId correspondant aux différentes catégories. Ces identifiants sont stockés dans ca_ipim_ids.

get_ca_products(category_url, ipim_id) :

- crée une session HTTP et ouvre d'abord la page de catégorie ;
- appelle ensuite l'API avec l'ipimId correspondant ;
- parcourt les pages de résultats jusqu'au nombre total de produits indiqué par l'API.

Les modèles sont dédupliqués grâce à leur identifiant usim.


2.4 Bonprix — HTML puis API
---------------------------

Chez Bonprix, les premiers produits sont présents dans le HTML initial, puis les suivants sont chargés par une API.

get_bonprix_products(category_url, category_id) :

- ouvre la page de catégorie avec une session requests ;
- récupère les premiers produits présents dans le HTML ;
- récupère le token CSRF nécessaire aux requêtes suivantes ;
- appelle l'API category-products-download pour charger la suite du catalogue par blocs de 60 produits.

L'offset indique à partir de quelle position du catalogue l'API doit reprendre la récupération. Les identifiants des catégories sont stockés dans bonprix_category_ids.

À la fin de cette exploration, les nombres de modèles récupérés sont comparés entre les catégories et les enseignes. Les catalogues ayant des tailles différentes, aucune limite identique de produits n'est imposée.


3. STRUCTURE DES DONNÉES COLLECTÉES
===================================

L'exploration précédente compte principalement les modèles. Pour le dataset final, une ligne correspond à une variante de couleur d'un modèle.

Cette structure est appliquée au moment de l'extraction des données. Les fonctions de collecte parcourent les modèles et leurs différentes variantes et construisent les lignes du dataset selon cette structure commune.

Un même modèle peut donc produire plusieurs lignes lorsqu'il existe dans plusieurs couleurs. Les tailles ne créent pas de nouvelles lignes : toutes les tailles disponibles sont regroupées dans tailles_disponibles.

Les quatre fichiers utilisent les mêmes variables :

- enseigne : enseigne du produit ;
- categorie : catégorie retenue ;
- nom_produit : nom du produit ;
- prix_actuel : prix affiché ;
- prix_initial : ancien prix lorsqu'il existe ;
- promotion : présence d'une promotion ;
- taux_reduction : pourcentage de réduction ;
- matiere : matière ou composition textile ;
- couleur : couleur de la variante ;
- tailles_disponibles : tailles disponibles ;
- url_produit : URL de la fiche produit ;
- date_collecte : date de collecte.

Cette structure commune permet de regrouper ensuite les quatre datasets dans data_analysis.ipynb.


4. COLLECTE DÉTAILLÉE PAR ENSEIGNE
==================================

4.1 C&A
-------

get_ca_products() récupère les modèles depuis l'API C&A. Chaque modèle contient une liste variants, correspondant notamment aux différentes couleurs.

extract_ca_products(category, products) :

    -parcourt chaque modèle puis ses différentes variantes de couleur ;

    -récupère le nom, le prix actuel (grossPrice), le prix initial (strikePrice), la couleur et l'URL de la variante ;

    -récupère les tailles disponibles à partir de isAvailable ;

    -détermine la présence d'une promotion et calcule le taux de réduction lorsqu'un prix initial est disponible ;

    -construit une ligne pour chaque variante de couleur.

Lorsqu'un prix initial existe, le produit est considéré en promotion et le taux de réduction est calculé.

La composition n'étant pas disponible dans les données du catalogue utilisées, get_ca_material(product_url) envoie une requête HTTP vers la fiche produit et analyse son contenu, et recherche materialComposition et retourne la composition textile lorsqu'elle est disponible.

Le résultat est enregistré dans ca_products.csv.


4.2 Bonprix
-----------

Pour la collecte finale, get_bonprix_products() récupère les produits via l'API. Cette API commence à l'offset 64 : les premiers produits présents uniquement dans le HTML initial ne sont donc pas inclus dans le dataset final Bonprix.

extract_bonprix_products(products, category) parcourt les modèles et leurs différentes couleurs et récupère notamment le nom, le prix actuel (minPrice), l'ancien prix (oldPrice), la couleur et l'URL.

Si oldPrice est renseigné, le produit est considéré en promotion et le taux de réduction est calculé.

La matière et les tailles n'étant pas disponibles dans l'API utilisée, les fiches produits sont ensuite parcourues pour enrichir les données :

extraire_matiere_bonprix(html) recherche la ligne " Matière " dans les informations détaillées et récupère la composition.

extraire_tailles_bonprix(html) recherche bonprixSize dans les scripts de la page, lit les données JSON correspondantes et récupère les tailles du produit sans doublon.

Jusqu'à 10 tentatives sont autorisées lorsqu'une page ne charge pas immédiatement les informations attendues. Les informations récupérées sont ensuite reliées aux produits par url_produit.

Le résultat est enregistré dans bonprix_products.csv.


4.3 Promod
----------

get_promod_product_links() et get_promod_products() récupèrent d'abord les URLs des fiches produits.

extract_promod_product(url, category) :

   - envoie une requête vers la fiche produit et analyse son HTML avec BeautifulSoup ;

   - récupère le nom et le prix actuel depuis le JSON-LD, ainsi que le prix initial, la couleur et les tailles depuis la page ;

   - récupère une première information sur la matière avec get_promod_material() ;

   - calcule le taux de réduction lorsqu'un prix initial est disponible ;

   - retourne les informations extraites pour la fiche produit.


Le nom et le prix actuel sont lus dans le JSON-LD, c'est-à-dire un bloc de données structurées intégré au HTML de la page.
Le prix initial est recherché dans la partie " Ancien prix ", puis le taux de réduction est calculé lorsqu'il est disponible.

get_promod_material(description) recherche dans un premier temps les principales matières dans la description du produit.

Cette information est ensuite enrichie grâce à genericComposition. En examinant les données intégrées aux pages Promod, cette information a été identifiée comme contenant une composition textile plus complète, notamment avec les pourcentages des différentes matières.

extraire_generic_composition(html) recherche genericComposition dans le HTML à l'aide d'une expression régulière, et nettoie et retourne la composition textile récupérée. 
Les compositions manquantes sont ensuite vérifiées et quelques cas non récupérés automatiquement sont complétés dans corrections_finales.

Le résultat est enregistré dans promod_products.csv.


4.4 Pimkie
----------

Pimkie nécessite Selenium pour parcourir les pages et les fiches produits.

get_pimkie_product_urls(driver, category_url) 
   - parcourt les pages de la catégorie avec Selenium et récupère data-product-url pour chaque carte produit ;

   - stocke les URLs dans un set pour supprimer les doublons ;

   - arrête la pagination lorsqu'une page contient moins de 40 produits et retourne les URLs récupérées.

extract_pimkie_product(driver, url, category) ouvre chaque fiche avec Selenium et recherche le script viewed_product et récupère :

- le nom et les premières informations de prix depuis le script viewed_product ;
- la couleur ;
- la composition depuis la section " Composition " ;
- les tailles disponibles à partir des variantes actives.

Une vérification a ensuite montré que les promotions récupérées depuis les fiches ne correspondaient pas toujours à celles affichées dans le catalogue.

get_pimkie_prices(driver, category_url) parcourt les pages du catalogue et récupère donc les informations promotionnelles directement depuis les cartes produits :

- prix actuel ;
- prix initial ;
- présence de la balise c-tag--discount ;
- taux de réduction affiché.

Si le taux de réduction n'est pas affiché mais que le prix actuel et le prix initial sont disponibles, il est calculé à partir de ces deux prix. 
Si le prix initial n'est pas disponible, aucun taux de réduction n'est calculé.

La table des prix est dédupliquée par url_produit, puis reliée au dataset principal avec une jointure many_to_one. Un même produit peut cependant rester présent dans plusieurs catégories si son URL apparaît dans plusieurs pages de catégories.

Le résultat est enregistré dans pimkie_products.csv.


5. CONTRÔLES ET FICHIERS GÉNÉRÉS
================================

Plusieurs contrôles sont réalisés pendant la collecte : nombre de produits récupérés, répartition par catégorie, valeurs manquantes, promotions, prix initiaux, taux de réduction et disponibilité des matières.

Ces vérifications sont réalisées après les principales étapes de collecte et d'enrichissement de chaque enseigne, 
afin de repérer d'éventuelles anomalies avant l'enregistrement des fichiers CSV.

Le notebook génère quatre fichiers :

- ca_products.csv
- bonprix_products.csv
- promod_products.csv
- pimkie_products.csv

Ces fichiers possèdent la même structure et sont utilisés comme données d'entrée dans data_analysis.ipynb.


6. PRÉREQUIS ET EXÉCUTION
=========================

Principales bibliothèques utilisées :

- pandas : manipulation des données ;
- requests : requêtes HTTP et appels aux API ;
- beautifulsoup4 : analyse du HTML ;
- selenium : navigation sur les pages dynamiques.

Le notebook utilise également des modules standards comme json, re, time et urllib.parse.

Une connexion Internet est nécessaire et Google Chrome doit être installé pour les parties utilisant Selenium.

Pour exécuter cette partie du projet :

1. installer les bibliothèques nécessaires ;
2. ouvrir categories.ipynb dans Jupyter Notebook, JupyterLab ou VS Code ;
3. vérifier que Google Chrome est disponible ;
4. exécuter les cellules dans l'ordre.

L'ordre est important car certaines parties réutilisent des fonctions et variables définies précédemment.

À la fin de l'exécution, les quatre fichiers CSV sont disponibles pour le prétraitement et l'analyse dans data_analysis.ipynb.

Remarque : les sites marchands peuvent modifier leur HTML, leurs API ou leur système de pagination. Les fonctions de scraping correspondent donc à la structure des sites au moment de la réalisation du projet et peuvent nécessiter une adaptation ultérieure.


7. CHARGEMENT ET INTÉGRATION DES DONNÉES
======================================

Cette partie correspond au notebook `data_analysis.ipynb`. Elle permet de regrouper les données collectées auprès des quatre enseignes, de les nettoyer et de réaliser une analyse exploratoire afin de comparer les caractéristiques des produits vestimentaires.

7.1 Chargement des fichiers CSV
-------------------------------

Les fichiers CSV générés lors du scraping de Bonprix, C&A, Pimkie et Promod sont chargés à l'aide de la bibliothèque Pandas.

Chaque fichier contient les informations collectées sur les produits : enseigne, catégorie, prix, promotions, tailles, couleurs et compositions textiles.

7.2 Regroupement des données
----------------------------

Les données des quatre enseignes sont regroupées dans un même DataFrame afin de faciliter leur traitement et leur comparaison.

Le jeu de données final contient **6 077 produits**, répartis comme suit :

- Bonprix : 2 560 produits
- C&A : 1 719 produits
- Pimkie : 1 174 produits
- Promod : 624 produits

Cette étape permet de travailler sur un jeu de données commun pour l'ensemble de l'analyse.

8. VÉRIFICATION ET NETTOYAGE DES DONNÉES
=======================================

Avant de commencer l'analyse exploratoire, plusieurs traitements sont réalisés pour vérifier la qualité des données et préparer les variables utilisées dans les statistiques et les visualisations.

8.1 Vérification de la structure des données
--------------------------------------------

Les premières vérifications portent sur les dimensions du DataFrame, les noms des colonnes, les types des variables et la présence éventuelle de doublons.

Ces contrôles permettent de repérer les anomalies qui pourraient influencer les résultats.

8.2 Analyse des valeurs manquantes
----------------------------------

Les valeurs manquantes sont examinées pour chaque colonne afin d'évaluer la qualité des informations collectées.

Certaines données peuvent être absentes selon les enseignes ou les produits, notamment les prix initiaux, les promotions, les tailles ou les informations de stock.

Les traitements sont adaptés aux variables concernées afin de conserver les données exploitables.

8.3 Préparation des prix et des promotions
-----------------------------------------

Les colonnes de prix sont préparées pour permettre les calculs statistiques.

Le prix actuel correspond au prix de vente du produit, tandis que le prix initial est utilisé lorsqu'une réduction est disponible.

Le taux de réduction est calculé à partir de ces deux valeurs afin d'analyser les promotions proposées par les différentes enseignes.

8.4 Harmonisation des variables
-------------------------------

Les types des colonnes sont vérifiés et adaptés aux analyses prévues.

Les variables numériques sont utilisées pour les calculs de prix et de réduction, tandis que les variables catégorielles permettent de comparer les enseignes et les catégories de vêtements.

8.5 Extraction de la matière dominante
--------------------------------------

Les descriptions des compositions textiles sont analysées automatiquement afin d'identifier la matière dominante de chaque produit.

Une fonction Python permet de :

- Normaliser les textes et les noms des matières.
- Extraire les pourcentages associés aux matières textiles.
- Harmoniser certaines appellations, notamment nylon et polyamide, ainsi que polyacrylique et acrylique.
- Privilégier la composition principale du vêtement.
- Écarter les compositions secondaires, comme les doublures, ceintures, cols ou bord-côtes, ainsi que les variantes de coloris.
- Éviter de compter plusieurs fois une même composition.
- Identifier la matière présentant le pourcentage le plus élevé dans la composition retenue.

Deux colonnes sont créées :

- `matiere_dominante` : matière principale identifiée.
- `pourcentage_matiere_dominante` : pourcentage correspondant à cette matière.

Après correction de l'extraction, **5 988 produits sur 6 077** possèdent une matière dominante identifiable, soit environ **98,5 %**. Les 89 autres produits ne disposent pas d'une matière dominante identifiable avec cette méthode.

Un contrôle supplémentaire a permis de vérifier qu'aucun pourcentage de matière dominante calculé ne dépasse 100 %.

9. ANALYSE EXPLORATOIRE DES DONNÉES
==================================

L'analyse exploratoire des données (EDA) permet de comprendre la répartition des produits et d'étudier les différences entre les quatre enseignes.

Elle repose sur des statistiques descriptives et plusieurs représentations graphiques.

9.1 Répartition des produits par enseigne et catégorie
------------------------------------------------------

La répartition des produits est étudiée selon les enseignes et les catégories de vêtements.

Les six catégories retenues sont :

- Pantalons : 2 154 produits
- T-shirts : 1 037 produits
- Jeans : 974 produits
- Vestes : 883 produits
- Chemises/Blouses : 593 produits
- Jupes : 436 produits

Les pantalons représentent la catégorie la plus présente dans le jeu de données.

9.2 Analyse des prix
--------------------

Les prix des produits sont analysés à l'aide de statistiques descriptives : moyenne, médiane, minimum et maximum.

Des graphiques permettent également de visualiser la distribution des prix et de comparer les enseignes.

Le prix médian global est de **25,99 €** et la majorité des vêtements se situe entre 10 € et 50 €.

Les prix moyens par enseigne sont :

- Bonprix : 35,13 €
- C&A : 27,06 €
- Pimkie : 19,15 €
- Promod : 26,29 €

Bonprix présente le prix moyen le plus élevé, tandis que Pimkie affiche le plus faible.

9.3 Analyse des promotions
--------------------------

Les promotions sont étudiées selon les enseignes et les catégories de vêtements.

Sur les 6 077 produits, **1 761 sont en promotion**, soit environ 29 % du jeu de données.

La proportion de produits en promotion varie selon les enseignes :

- Bonprix : 14,14 %
- C&A : 27,87 %
- Pimkie : 50,60 %
- Promod : 52,24 %

Promod et Pimkie présentent les proportions de produits en promotion les plus élevées.

L'analyse par catégorie montre également que les chemises et blouses (44,86 %) et les T-shirts (42,43 %) sont plus fréquemment en promotion que les jeans (16,74 %) et les vestes (19,59 %).

9.4 Analyse des tailles
-----------------------

Les tailles disponibles sont analysées afin de comparer la diversité des tailles proposées par les enseignes.

Cette analyse porte sur **6 075 produits exploitables**, deux produits C&A ne disposant pas de liste de tailles exploitable.

Le nombre moyen de tailles disponibles par produit varie selon les enseignes.

Bonprix propose en moyenne 8,61 tailles par produit, contre 4,30 chez C&A.

9.5 Analyse des matières textiles
---------------------------------

Les compositions textiles sont étudiées pour identifier les matières les plus présentes dans les vêtements.

Le coton apparaît dans 52,19 % des produits, le polyester dans 48,02 % et l'élasthanne dans 47,96 %.

Une seconde analyse s'appuie sur la matière dominante calculée lors du nettoyage des données.

Après harmonisation des compositions textiles, une matière dominante est identifiée pour **5 988 produits**.

Les matières dominantes les plus fréquentes sont :

- Coton : 2 930 produits
- Polyester : 1 832 produits
- Viscose : 726 produits
- Polyamide : 197 produits
- Lin : 126 produits
- Lyocell : 86 produits
- Laine : 38 produits
- Modal : 28 produits
- Acrylique : 25 produits

Les 89 produits restants ne possèdent pas de matière dominante identifiable.

L'analyse des prix selon la matière dominante est réalisée sur les matières représentées par au moins 30 produits.

Les prix moyens obtenus sont :

- Laine : 76,02 €
- Polyester : 34,56 €
- Lin : 30,91 €
- Lyocell : 25,29 €
- Coton : 25,18 €
- Polyamide : 22,56 €
- Viscose : 21,17 €

La laine présente le prix moyen le plus élevé parmi les matières étudiées. Cependant, les différences de prix observées peuvent aussi être liées à la 
catégorie du vêtement ou à l'enseigne. Cette relation est donc approfondie dans la suite de 
l'analyse à l'aide d'un test de Kruskal-Wallis et d'une régression linéaire multiple prenant en compte ces différents facteurs.


10. TECHNIQUES STATISTIQUES D'ANALYSE EXPLORATOIRE
=================================================

Plusieurs techniques statistiques sont appliquées pour approfondir l'analyse des relations entre les variables : 
corrélation de Pearson, test du Chi-deux, test de Kruskal-Wallis et régression linéaire multiple.


10.1 Corrélation de Pearson
---------------------------

Le coefficient de Pearson est utilisé pour étudier les relations linéaires entre les variables numériques.

Deux relations sont analysées :

- Prix actuel et taux de réduction.
- Prix initial et taux de réduction.

Une corrélation négative modérée est observée entre le prix actuel et le taux de réduction (r = -0,4282).

En revanche, la corrélation entre le prix initial et le taux de réduction est quasiment nulle (r = 0,0224 ; p-value = 0,3487).

Une analyse par enseigne permet également de mettre en évidence des différences, notamment une forte corrélation négative chez Pimkie (r = -0,8649).

Ces résultats sont interprétés avec prudence, car le taux de réduction est lui-même calculé à partir des prix.

10.2 Test du Chi-deux
---------------------

Le test du Chi-deux est utilisé pour étudier l'association entre deux variables catégorielles.

Deux relations sont étudiées :

- Enseigne et présence d'une promotion.
- Catégorie du vêtement et présence d'une promotion.

Les résultats sont statistiquement significatifs :

- Enseigne et promotion : χ² = 705,5791 ; p-value < 0,05.
- Catégorie et promotion : χ² = 319,4433 ; p-value < 0,05.

Ces résultats indiquent que la présence d'une promotion est associée à l'enseigne et à la catégorie du vêtement.

10.3 Test de Kruskal-Wallis
---------------------------

Le test de Kruskal-Wallis est utilisé pour comparer les distributions des prix entre plusieurs groupes.

Trois comparaisons sont réalisées :

- Prix selon l'enseigne : H = 749,8803 ; p-value < 0,001.
- Prix selon la catégorie : H = 2656,5401 ; p-value < 0,001.
- Prix selon la matière dominante : H = 495,5319 ; p-value < 0,001.

Les trois tests sont statistiquement significatifs. Les distributions de prix diffèrent donc selon l'enseigne, la catégorie du vêtement et la matière dominante.

Le test de Kruskal-Wallis étant un test global, ces résultats indiquent qu'au moins un groupe diffère des autres pour chacune de ces comparaisons, 
sans conclure que toutes les paires de groupes sont différentes.


10.4 Régression linéaire multiple
---------------------------------

Pour aller plus loin dans l'analyse du lien entre la matière et le prix, une régression linéaire multiple est réalisée.

L'objectif est de vérifier si les différences de prix selon la matière restent présentes lorsqu'on prend également en compte la catégorie du vêtement et l'enseigne. Le modèle utilisé est :

**log(prix) ~ matière dominante + catégorie + enseigne**

Le modèle obtient un R² de **0,530**, ce qui signifie que les variables prises en compte expliquent ensemble environ **53 % des variations du logarithme du prix**.

Le coton est utilisé comme référence pour comparer les matières. Les résultats montrent que la laine est associée aux prix les plus élevés.
 Le lin, le polyester et le polyamide sont également associés à des prix plus élevés que le coton. À l'inverse, la viscose est associée à des prix plus faibles. 
 Pour le lyocell, aucune différence significative avec le coton n'est observée.

La matière reste donc associée au prix même lorsqu'on tient compte de la catégorie du vêtement et de l'enseigne. 
Ces résultats montrent une association et non une relation de causalité.


11. VISUALISATIONS AVANCÉES
==========================

Des visualisations complémentaires sont réalisées pour mieux représenter les différences entre les enseignes et les catégories.

11.1 Violin plot des prix
-------------------------

Un violin plot permet de comparer les distributions des prix selon les enseignes.

Cette représentation met en évidence la dispersion des prix, leur concentration et les différences de distribution entre les quatre enseignes.

11.2 Heatmap des promotions
---------------------------

Une heatmap permet de visualiser les proportions de produits en promotion selon les enseignes et les catégories de vêtements.

Elle facilite l'identification des combinaisons enseigne-catégorie présentant les fréquences de promotion les plus élevées ou les plus faibles.

12. SYNTHÈSE ET LIMITES DE L'ANALYSE
===================================

L'analyse exploratoire met en évidence plusieurs différences entre les enseignes concernant les prix, les promotions, les tailles disponibles et les matières textiles.

Les résultats montrent notamment :

- Des prix moyens différents selon les enseignes et la catégorie du vêtement.
- Des proportions de promotions plus importantes chez Pimkie et Promod.
- Des différences dans le nombre de tailles proposées.
- Une forte représentation du coton, du polyester et de la viscose parmi les matières dominantes.
- Des différences de prix moyens selon les matières.
- Des associations statistiques entre les promotions, les enseignes et les catégories.

L'étude présente néanmoins certaines limites.

Les données proviennent des produits collectés lors du scraping et ne représentent pas nécessairement l'ensemble des catalogues des enseignes.

Certaines informations, notamment les quantités en stock, ne sont pas disponibles.

La matière dominante n'a pas pu être identifiée pour **89 produits**. Pour les compositions comportant plusieurs parties ou coloris, l'extraction automatique repose sur la composition principale retenue par la fonction et peut donc présenter certaines limites.

Enfin, les associations statistiques observées ne permettent pas d'établir des relations de causalité.

13. PRÉREQUIS ET EXÉCUTION DE L'ANALYSE
======================================

13.1 Environnement
------------------

L'analyse est réalisée en Python dans le notebook Jupyter `data_analysis.ipynb`.

Les principales bibliothèques utilisées sont :

- `pandas` : chargement, nettoyage et manipulation des données.
- `numpy` : calculs numériques.
- `matplotlib` : création des graphiques.
- `seaborn` : visualisations statistiques.
- `scipy.stats` : tests statistiques et calcul des corrélations.
- `re` : extraction des matières textiles à partir des descriptions.
- `unicodedata` : normalisation des caractères.
- statsmodels : estimation du modèle de régression linéaire multiple.

13.2 Exécution
--------------

Pour reproduire l'analyse :

1. Disposer des fichiers CSV générés lors du scraping des quatre enseignes.
2. Ouvrir le notebook `data_analysis.ipynb` dans un environnement Jupyter ou VS Code.
3. Vérifier les chemins d'accès aux fichiers CSV.
4. Exécuter les cellules du notebook dans l'ordre, du chargement des données jusqu'à la synthèse des résultats.

L'exécution complète permet de reproduire les étapes de préparation, les statistiques descriptives, les tests statistiques et les visualisations de l'analyse exploratoire.
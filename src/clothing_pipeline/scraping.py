"""Scraping functions extracted from categories.ipynb. No collection at import."""

import json
import re
import time
from datetime import date
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By

REQUEST_DELAY = 1

headers = {"User-Agent": "Mozilla/5.0"}


def get_ca_products(category_url, ipim_id):

    session = requests.Session()

    ca_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/155.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Content-Type": "application/json",
        "Origin": "https://www.c-and-a.com",
        "Referer": category_url,
        "x-country": "fr",
        "x-language": "fr",
        "x-request-url": category_url,
        "x-tracking": "false",
    }

    time.sleep(REQUEST_DELAY)
    response = session.get(category_url, headers=ca_headers, timeout=20)
    response.raise_for_status()

    api_url = "https://www.c-and-a.com/api?o=list"

    all_products = []
    page = 0

    while True:
        payload = {
            "extensions": {
                "persistedQuery": {
                    "version": 1,
                    "sha256Hash": "aa4425d06d20317473858daed7406894b0ff69cf68e446befc7df59cb5199aac",
                }
            },
            "variables": {
                "ipimId": ipim_id,
                "filter": [],
                "fetchNavigation": True,
                "refetchOnZeroResults": False,
                "page": page,
            },
        }

        time.sleep(REQUEST_DELAY)
        response = session.post(api_url, headers=ca_headers, json=payload, timeout=20)

        response.raise_for_status()

        data = response.json()["data"]["list"]
        products = data["products"]

        if len(products) == 0:
            break

        all_products.extend(products)

        if len(all_products) >= data["productCount"]:
            break

        page += 1

    unique_products = {product["usim"]: product for product in all_products}

    return list(unique_products.values())


def get_ca_material(product_url):

    time.sleep(REQUEST_DELAY)
    response = requests.get(product_url, headers=headers, timeout=20)

    response.raise_for_status()

    match = re.search(r'"materialComposition":\s*\[(.*?)\]', response.text)

    if not match:
        return None

    materials = re.findall(r'"materials":\s*\[(.*?)\]', match.group(0))

    if not materials:
        return None

    values = re.findall(r'"([^"]+)"', materials[0])

    return " | ".join(values)


def extract_ca_products(category, products):

    rows = []

    for product in products:
        product_url = "https://www.c-and-a.com" + product["variants"][0]["uri"]

        material = get_ca_material(product_url)

        for variant in product["variants"]:
            price = variant["price"]

            current_price = price["grossPrice"]
            initial_price = price["strikePrice"]

            promotion = initial_price is not None

            if promotion and initial_price != 0:
                discount_rate = round((initial_price - current_price) / initial_price * 100, 2)
            else:
                discount_rate = None

            available_sizes = [size["label"] for size in variant["sizes"] if size["isAvailable"]]

            rows.append(
                {
                    "enseigne": "C&A",
                    "categorie": category,
                    "nom_produit": product["name"],
                    "prix_actuel": current_price,
                    "prix_initial": initial_price,
                    "promotion": promotion,
                    "taux_reduction": discount_rate,
                    "matiere": material,
                    "couleur": variant["color"]["label"],
                    "tailles_disponibles": available_sizes,
                    "url_produit": ("https://www.c-and-a.com" + variant["uri"]),
                }
            )

    return rows


def scrape_ca(selected_categories, category_urls, ca_ipim_ids):
    all_ca_rows = []

    for category in selected_categories:
        print("Scraping :", category)

        products = get_ca_products(category_urls[category]["C&A"], ca_ipim_ids[category])

        rows = extract_ca_products(category, products)

        all_ca_rows.extend(rows)

        print(len(products), "modèles →", len(rows), "variantes")

    df_ca = pd.DataFrame(all_ca_rows)
    df_ca["date_collecte"] = date.today().isoformat()
    return df_ca


def get_bonprix_products(category_url, category_id):

    session = requests.Session()

    time.sleep(REQUEST_DELAY)
    response = session.get(category_url, headers=headers, timeout=20)

    response.raise_for_status()

    csrf_token = session.cookies.get("csrf-token-ssr")

    api_url = f"https://www.bonprix.fr/api/catalog/category-products-download/{category_id}"

    api_headers = {
        "User-Agent": headers["User-Agent"],
        "Accept": "*/*",
        "Referer": category_url,
        "current-page": category_url,
        "x-referer": category_url,
        "x-requested-with": "XMLHttpRequest",
        "csrf-token": csrf_token,
    }

    products = []

    # Les premiers produits sont chargés dans le HTML.
    # L'API charge les produits suivants à partir de l'offset 64.
    offset = 64

    while True:
        params = {"maxResults": 60, "offset": offset, "page": "see-more"}

        time.sleep(REQUEST_DELAY)
        response = session.get(api_url, headers=api_headers, params=params, timeout=20)

        response.raise_for_status()

        data = response.json()

        if not data.get("success"):
            break

        page_products = json.loads(data["body"]["products"])

        if len(page_products) == 0:
            break

        products.extend(page_products)

        if len(page_products) < 60:
            break

        offset += 60

    return products


def extract_bonprix_products(products, category):

    rows = []

    for product in products:
        for color in product["colors"]:
            current_price = color["minPrice"]
            initial_price = color["oldPrice"]

            if initial_price == 0:
                initial_price = None

            promotion = initial_price is not None

            if promotion:
                discount_rate = round((initial_price - current_price) / initial_price * 100, 2)
            else:
                discount_rate = None

            product_url = (
                "https://www.bonprix.fr/"
                + product["friendlyName"]
                + "/p-"
                + str(product["styleId"])
                + "/"
                + color["catalogNumber"]
                + "/"
            )

            rows.append(
                {
                    "enseigne": "Bonprix",
                    "categorie": category,
                    "nom_produit": product["name"],
                    "prix_actuel": current_price,
                    "prix_initial": initial_price,
                    "promotion": promotion,
                    "taux_reduction": discount_rate,
                    "matiere": None,
                    "couleur": color["colorName"],
                    "tailles_disponibles": None,
                    "url_produit": product_url,
                }
            )

    return rows


def extraire_matiere_bonprix(html):
    soup = BeautifulSoup(html, "html.parser")

    for li in soup.select("li.product-page-detailed-info__li"):
        strong = li.find("strong")
        span = li.find("span")

        if strong and span and strong.get_text(strip=True) == "Matière":
            return span.get_text(" ", strip=True)

    return None


def extraire_tailles_bonprix(html):
    soup = BeautifulSoup(html, "html.parser")

    script_produit = None

    for script in soup.find_all("script"):
        contenu = script.get_text()

        if '"bonprixSize"' in contenu:
            script_produit = contenu
            break

    if script_produit is None:
        return None

    try:
        data = json.loads(script_produit)
    except json.JSONDecodeError:
        return None

    tailles = []

    for element in data:
        if not isinstance(element, dict):
            continue

        if not all(cle in element for cle in ["sizeId", "size", "bonprixSize", "sapProductId"]):
            continue

        ref = element["bonprixSize"]

        if isinstance(ref, int) and 0 <= ref < len(data):
            taille = data[ref]

            if isinstance(taille, (str, int, float)):
                taille = str(taille).replace("&nbsp;", " ").strip()

                if taille and taille not in tailles:
                    tailles.append(taille)

    if tailles:
        return ", ".join(tailles)

    return None


def enrich_bonprix(df_bonprix):
    urls_uniques = df_bonprix["url_produit"].dropna().unique()

    resultats_bonprix = {}

    session = requests.Session()

    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/156.0.0.0 Safari/537.36"
            )
        }
    )

    MAX_TENTATIVES = 10

    print("\nURLs à traiter :", len(urls_uniques))

    for i, url in enumerate(urls_uniques, start=1):
        matiere_finale = None
        tailles_finales = None

        for tentative in range(MAX_TENTATIVES):
            try:
                time.sleep(REQUEST_DELAY)
                response = session.get(url, timeout=20)

                if response.status_code != 200:
                    continue

                html = response.text

                # Vérifie que les données produit attendues sont présentes
                if '"bonprixSize"' not in html:
                    continue

                tailles = extraire_tailles_bonprix(html)
                matiere = extraire_matiere_bonprix(html)

                # Les tailles confirment que les données produit ont bien été récupérées.
                # La matière peut légitimement être absente.
                if tailles is not None:
                    tailles_finales = tailles
                    matiere_finale = matiere

                    break

            except requests.RequestException:
                continue

        resultats_bonprix[url] = {"matiere": matiere_finale, "tailles_disponibles": tailles_finales}

        if i % 100 == 0:
            print(f"{i} / {len(urls_uniques)}")

    print("\nExtraction terminée.")
    df_bonprix["matiere"] = df_bonprix["url_produit"].map(
        lambda url: resultats_bonprix.get(url, {}).get("matiere")
    )

    df_bonprix["tailles_disponibles"] = df_bonprix["url_produit"].map(
        lambda url: resultats_bonprix.get(url, {}).get("tailles_disponibles")
    )
    return df_bonprix


def scrape_bonprix(selected_categories, category_urls, bonprix_category_ids):
    all_bonprix_rows = []

    for category in selected_categories:
        print("Scraping :", category)

        products = get_bonprix_products(
            category_urls[category]["Bonprix"], bonprix_category_ids[category]
        )

        rows = extract_bonprix_products(products, category)

        all_bonprix_rows.extend(rows)

        print(len(products), "modèles →", len(rows), "variantes")
    df_bonprix = pd.DataFrame(all_bonprix_rows)
    df_bonprix = enrich_bonprix(df_bonprix)
    df_bonprix["date_collecte"] = date.today().isoformat()
    return df_bonprix


def get_promod_product_links(url):

    time.sleep(REQUEST_DELAY)
    response = requests.get(url, headers=headers, timeout=20)

    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    product_links = set()

    for link in soup.find_all("a", href=True):
        href = link["href"]

        if re.search(r"--p\d+/?$", href):
            product_links.add(urljoin(url, href))

    return sorted(product_links)


def get_promod_products(category_url):

    all_product_links = set()

    for section in range(1, 10):
        url = f"{category_url}?section={section}"

        links = get_promod_product_links(url)

        before = len(all_product_links)

        all_product_links.update(links)

        if len(all_product_links) == before:
            break

    return sorted(all_product_links)


def get_promod_material(description):

    if not description:
        return None

    description = description.lower()

    materials = [
        "coton",
        "laine",
        "lin",
        "viscose",
        "polyester",
        "polyamide",
        "élasthanne",
        "lyocell",
        "acrylique",
        "modal",
    ]

    found = []

    for material in materials:
        if material in description:
            found.append(material)

    if found:
        return " | ".join(found)

    return None


def extract_promod_product(url, category):

    time.sleep(REQUEST_DELAY)
    response = requests.get(url, headers=headers, timeout=20)

    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Données JSON-LD
    json_tag = soup.find("script", type="application/ld+json")

    data = json.loads(json_tag.string)

    # Nom du produit
    name = data.get("name")

    # Prix actuel
    current_price = data["offers"].get("price")

    # Prix initial
    promo_text = soup.find(string=lambda text: text and "Ancien prix" in text)

    if promo_text:
        match = re.search(r"Ancien prix\s+([\d,]+)", promo_text)

        if match:
            initial_price = float(match.group(1).replace(",", "."))
        else:
            initial_price = None

    else:
        initial_price = None

    # Promotion
    promotion = initial_price is not None

    # Taux de réduction
    if promotion and initial_price != 0:
        discount_rate = round((initial_price - current_price) / initial_price * 100, 2)

    else:
        discount_rate = None

    # Couleur
    color_tag = soup.find("span", class_="pmd-productColors_colorName")

    color = color_tag.get_text(strip=True) if color_tag else None

    # Matière
    description = data.get("description", "")

    material = get_promod_material(description)

    # Tailles disponibles
    size_tags = soup.select(".pmd-productSize--available .pmd-productSize_thumbnail")

    available_sizes = [tag.get_text(strip=True) for tag in size_tags]

    return {
        "enseigne": "Promod",
        "categorie": category,
        "nom_produit": name,
        "prix_actuel": current_price,
        "prix_initial": initial_price,
        "promotion": promotion,
        "taux_reduction": discount_rate,
        "matiere": material,
        "couleur": color,
        "tailles_disponibles": available_sizes,
        "url_produit": url,
    }


def extraire_generic_composition(html):

    # CAS 1 :
    # composition et genericComposition sont deux valeurs différentes
    match = re.search(
        r'"composition":(\d+),'
        r'"genericComposition":(\d+),'
        r'"greenComposition":(\d+)'
        r".*?"
        r'"principale\s+[^"]*"'
        r"\s*,\s*"
        r'"principale\s+([^"]*)"',
        html,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if match:
        return match.group(4).strip()

    # CAS 2 :
    # composition et genericComposition pointent vers la même valeur
    match = re.search(
        r'"composition":(\d+),'
        r'"genericComposition":\1'
        r".*?"
        r'"principale\s+([^"]*)"',
        html,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if match:
        return match.group(2).strip()

    return None


def enrich_promod(df_promod):
    urls = df_promod["url_produit"].dropna().unique()
    resultats_generic = []

    for i, url in enumerate(urls, 1):
        try:
            time.sleep(REQUEST_DELAY)
            response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
            response.raise_for_status()

            matiere = extraire_generic_composition(response.text)

        except Exception:  # noqa: BLE001
            matiere = None

        resultats_generic.append({"url": url, "matiere_new": matiere})

        if i % 50 == 0:
            print(f"{i}/{len(urls)} URLs traitées")

    audit_generic = pd.DataFrame(resultats_generic)
    corrections_finales = {
        "https://www.promod.fr/fr-fr/jupe-midi-imprimee-femme-imprime-kaki--p253511/": "100% coton",
        "https://www.promod.fr/fr-fr/blazer-sans-manches-femme-noir--p253474/": "89% polyester, 11% laine, doublure 100% polyester",
        "https://www.promod.fr/fr-fr/blouse-brodee-a-volants-femme-carreaux-marine--p254900/": "100% coton, broderies 100% polyester",
    }

    for url, matiere in corrections_finales.items():
        audit_generic.loc[audit_generic["url"] == url, "matiere_new"] = matiere
    mapping_matiere = dict(zip(audit_generic["url"], audit_generic["matiere_new"]))

    df_promod["matiere"] = df_promod["url_produit"].map(mapping_matiere)
    return df_promod


def scrape_promod(selected_categories, category_urls):
    all_promod_rows = []

    for category in selected_categories:
        print("Scraping :", category)

        product_links = get_promod_products(category_urls[category]["Promod"])

        category_rows = []

        for url in product_links:
            try:
                row = extract_promod_product(url, category)

                category_rows.append(row)

            except Exception as e:  # noqa: BLE001
                print("Erreur :", url, "-", e)

        all_promod_rows.extend(category_rows)

        print(len(product_links), "produits →", len(category_rows), "variantes récupérées")
    df_promod = pd.DataFrame(all_promod_rows)
    df_promod = enrich_promod(df_promod)
    df_promod["date_collecte"] = date.today().isoformat()
    return df_promod


def extract_pimkie_product(driver, url, category):

    driver.get(url)
    time.sleep(2)

    soup = BeautifulSoup(driver.page_source, "html.parser")

    # Nom et prix
    script = soup.find("script", id="viewed_product")

    script_text = script.get_text() if script else ""

    # Nom
    name_match = re.search(r'Name:\s*"([^"]+)"', script_text)

    name = name_match.group(1).replace("\\/", "/") if name_match else None

    # Prix actuel
    price_match = re.search(r'Value:\s*"([\d,]+)"', script_text)

    current_price = float(price_match.group(1).replace(",", ".")) if price_match else None

    # Prix initial
    initial_match = re.search(r'CompareAtPrice:\s*"([\d,]+)', script_text)

    if initial_match:
        initial_price = float(initial_match.group(1).replace(",", "."))

        if initial_price == 0:
            initial_price = None

    else:
        initial_price = None

    # Promotion
    promotion = initial_price is not None

    # Taux de réduction
    if promotion and current_price is not None and initial_price != 0:
        discount_rate = round((initial_price - current_price) / initial_price * 100, 2)

    else:
        discount_rate = None

    # Couleur
    color = None

    color_tag = soup.find(string=lambda text: text and "Couleur :" in text)

    if color_tag:
        color_text = color_tag.parent.get_text(" ", strip=True)

        color = color_text.replace("Couleur :", "").strip()

    # Composition
    material = None

    composition_title = soup.find(string=lambda text: text and text.strip() == "Composition")

    if composition_title:
        composition_container = composition_title.parent.parent

        material_tag = composition_container.find("span", class_="metafield-multi_line_text_field")

        if material_tag:
            material = material_tag.get_text(" ", strip=True)

    # Tailles disponibles
    size_inputs = soup.find_all(
        "input", class_=lambda classes: classes and "js-product-variant" in classes
    )

    available_sizes = []

    for size_input in size_inputs:
        size = size_input.get("value")

        if size and not size_input.has_attr("disabled") and size not in available_sizes:
            available_sizes.append(size)

    return {
        "enseigne": "Pimkie",
        "categorie": category,
        "nom_produit": name,
        "prix_actuel": current_price,
        "prix_initial": initial_price,
        "promotion": promotion,
        "taux_reduction": discount_rate,
        "matiere": material,
        "couleur": color,
        "tailles_disponibles": available_sizes,
        "url_produit": url,
    }


def get_pimkie_product_urls(driver, category_url):

    product_urls = set()

    for page in range(1, 20):
        separator = "&" if "?" in category_url else "?"
        url = f"{category_url}{separator}page={page}"

        driver.get(url)
        time.sleep(3)

        cards = driver.find_elements(By.CSS_SELECTOR, 'article[data-id="card-product"]')

        page_urls = set()

        for card in cards:
            product_url = card.get_attribute("data-product-url")

            if product_url:
                page_urls.add(product_url)

        product_urls.update(page_urls)

        print("Page", page, ":", len(page_urls), "produits")

        if len(page_urls) < 40:
            break

    return sorted(product_urls)


def get_pimkie_prices(driver, category_url):

    rows = []

    for page in range(1, 20):
        separator = "&" if "?" in category_url else "?"
        url = f"{category_url}{separator}page={page}"

        driver.get(url)
        time.sleep(3)

        cards = driver.find_elements(By.CSS_SELECTOR, 'article[data-id="card-product"]')

        for card in cards:
            product_url = card.get_attribute("data-product-url")

            soup_card = BeautifulSoup(card.get_attribute("outerHTML"), "html.parser")

            # Prix affichés dans la carte
            prices = []

            for text in soup_card.stripped_strings:
                if re.fullmatch(r"\d+[,.]\d+\s*€", text):
                    value = float(text.replace("€", "").replace(",", ".").strip())

                    if value not in prices:
                        prices.append(value)

            # Réduction affichée
            discount_tag = soup_card.find("div", class_="c-tag--discount")

            if discount_tag:
                match = re.search(r"(\d+)", discount_tag.get_text(strip=True))

                discount_rate = float(match.group(1)) if match else None

                promotion = True

            else:
                discount_rate = None
                promotion = False

            # Prix
            current_price = prices[0] if len(prices) >= 1 else None

            initial_price = prices[1] if len(prices) >= 2 else None

            rows.append(
                {
                    "url_produit": product_url,
                    "prix_actuel_card": current_price,
                    "prix_initial_card": initial_price,
                    "promotion_card": promotion,
                    "taux_reduction_card": discount_rate,
                }
            )

        print("Page", page, ":", len(cards), "produits")

        if len(cards) < 40:
            break

    return rows


def scrape_pimkie(selected_categories, category_urls):
    driver = webdriver.Chrome()
    try:
        driver.set_page_load_timeout(30)
        all_pimkie_rows = []

        for category in selected_categories:
            print("\nScraping :", category)

            # Récupération des URLs des produits
            product_urls = get_pimkie_product_urls(driver, category_urls[category]["Pimkie"])

            category_rows = []

            # Récupération des informations de chaque produit
            for i, url in enumerate(product_urls, start=1):
                try:
                    row = extract_pimkie_product(driver, url, category)

                    category_rows.append(row)

                except Exception as e:  # noqa: BLE001
                    print("Erreur :", url, "-", e)

                if i % 20 == 0:
                    print(i, "/", len(product_urls), "produits traités")

            all_pimkie_rows.extend(category_rows)

            print(len(product_urls), "produits →", len(category_rows), "variantes récupérées")
        all_pimkie_prices = []

        for category in selected_categories:
            print("\nCatégorie :", category)

            rows = get_pimkie_prices(driver, category_urls[category]["Pimkie"])

            all_pimkie_prices.extend(rows)
    finally:
        driver.quit()

    df_pimkie = pd.DataFrame(all_pimkie_rows)
    df_pimkie_prices = pd.DataFrame(all_pimkie_prices)
    mask = (
        df_pimkie_prices["promotion_card"]
        & df_pimkie_prices["taux_reduction_card"].isna()
        & df_pimkie_prices["prix_initial_card"].notna()
    )

    df_pimkie_prices.loc[mask, "taux_reduction_card"] = (
        (
            df_pimkie_prices.loc[mask, "prix_initial_card"]
            - df_pimkie_prices.loc[mask, "prix_actuel_card"]
        )
        / df_pimkie_prices.loc[mask, "prix_initial_card"]
        * 100
    ).round(2)
    df_pimkie_prices_unique = df_pimkie_prices.drop_duplicates(
        subset=["url_produit"], keep="first"
    ).copy()

    print("Lignes promotion :", len(df_pimkie_prices_unique))

    print("URLs uniques :", df_pimkie_prices_unique["url_produit"].nunique())
    df_pimkie = df_pimkie.merge(
        df_pimkie_prices_unique, on="url_produit", how="left", validate="many_to_one"
    )

    print("Nombre de lignes :", len(df_pimkie))
    df_pimkie["prix_actuel"] = df_pimkie["prix_actuel_card"]
    df_pimkie["prix_initial"] = df_pimkie["prix_initial_card"]
    df_pimkie["promotion"] = df_pimkie["promotion_card"]
    df_pimkie["taux_reduction"] = df_pimkie["taux_reduction_card"]
    df_pimkie = df_pimkie.drop(
        columns=["prix_actuel_card", "prix_initial_card", "promotion_card", "taux_reduction_card"]
    )
    df_pimkie["date_collecte"] = date.today().isoformat()
    return df_pimkie

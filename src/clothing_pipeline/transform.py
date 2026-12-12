import ast
import re
import unicodedata

import pandas as pd


def remove_duplicates(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    return df.drop_duplicates().reset_index(drop=True)


def normalize_dates(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["date_collecte"] = pd.to_datetime(df["date_collecte"], format="mixed", dayfirst=True)
    return df


def convertir_tailles(valeur):
    if isinstance(valeur, str):
        valeur = valeur.strip()

        if valeur.startswith("["):
            try:
                valeur = ast.literal_eval(valeur)
            except (ValueError, SyntaxError):
                valeur = valeur.split(",")
        else:
            valeur = valeur.split(",")

    if not isinstance(valeur, list):
        return []

    tailles = [str(t).strip() for t in valeur if str(t).strip()]
    return list(dict.fromkeys(tailles))


def normaliser_texte(valeur):
    texte = unicodedata.normalize("NFKD", str(valeur).lower())
    return "".join(caractere for caractere in texte if not unicodedata.combining(caractere))


def extraire_matiere_dominante(row):

    valeur = row["matiere"]
    enseigne = row["enseigne"]

    if pd.isna(valeur):
        return pd.Series([None, None])

    texte = normaliser_texte(valeur)

    # Bonprix : conserver la composition du dessus
    if enseigne == "Bonprix" and "dessus:" in texte:
        texte = texte.split("dessus:", 1)[1]

    # Séparer les différentes parties du vêtement
    separateurs = (
        r"\s*[;|]\s*(?="
        r"(?:partie\s+\w+|piece\s+principale|"
        r"matiere\s+exterieure(?:\s+\d+)?|"
        r"ceinture|doublure|incrustation|ornement|"
        r"avant|arriere|dessus|finition)\s*:)"
        r"|"
        r"[,;|]\s*(?="
        r"(?:interieur|resille|col|poches?|manches?|"
        r"doublure|ceinture|bord[\s-]*cote|"
        r"bande\s+de\s+proprete|autre\s+tissu)\b)"
        r"|"
        r"[,;]\s*(?="
        r"(?:noir|blanc|gris|bleu|denim|twill|"
        r"anthracite|coloris|variante)\b)"
    )

    texte = re.split(separateurs, texte, maxsplit=1)[0]

    # Retirer les compositions secondaires
    texte = re.split(
        r"(?:^|[,;|.]\s*|\s+)(?:"
        r"ceinture|"
        r"doublure(?:\s+poche)?|"
        r"manches?|"
        r"poches?|"
        r"matiere secondaire|"
        r"empiecement|"
        r"autre partie|"
        r"dos|"
        r"bords?[\s-]*cotes?|"
        r"bande\s+de\s+proprete|"
        r"autre\s+tissu|"
        r"broderies?|"
        r"dentelle|"
        r"pompon|"
        r"enduction"
        r")\s*:?",
        texte,
        maxsplit=1,
    )[0]

    # Extraire les couples pourcentage / matière
    matches = re.findall(r"(\d+(?:[.,]\d+)?)\s*%\s*([a-z]+)", texte)

    matieres_connues = {
        "coton",
        "polyester",
        "viscose",
        "elasthanne",
        "polyamide",
        "lin",
        "laine",
        "acrylique",
        "lyocell",
        "modal",
        "soie",
    }

    # Harmoniser les noms des matières
    composition = []

    for pourcentage, matiere in matches:
        if matiere == "nylon":
            matiere = "polyamide"
        elif matiere == "polyacrylique":
            matiere = "acrylique"

        if matiere in matieres_connues:
            composition.append((matiere, float(pourcentage.replace(",", "."))))

    if not composition:
        return pd.Series([None, None])

    # Éviter de compter deux fois une composition identique
    if len(composition) % 2 == 0:
        milieu = len(composition) // 2

        if composition[:milieu] == composition[milieu:]:
            composition = composition[:milieu]

    # Additionner les pourcentages d'une même matière
    proportions = {}

    for matiere, pourcentage in composition:
        proportions[matiere] = proportions.get(matiere, 0) + pourcentage

    # Identifier la matière dominante
    matiere_dominante = max(proportions, key=proportions.get)

    return pd.Series([matiere_dominante, proportions[matiere_dominante]])


def transform_materials(df):
    df = df.copy()

    df[["matiere_dominante", "pourcentage_matiere_dominante"]] = df.apply(
        extraire_matiere_dominante, axis=1
    )

    remplacement_matieres = {"polyacrylique": "acrylique", "nylon": "polyamide"}

    df["matiere_dominante"] = df["matiere_dominante"].replace(remplacement_matieres)

    return df

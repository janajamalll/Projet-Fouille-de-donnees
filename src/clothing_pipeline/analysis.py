import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import chi2_contingency, kruskal, pearsonr


def pearson_correlation(df, prix_col):
    df_pearson = df.loc[df["promotion"] == True, ["enseigne", prix_col, "taux_reduction"]].copy()

    for col in [prix_col, "taux_reduction"]:
        df_pearson[col] = pd.to_numeric(df_pearson[col], errors="coerce")

    df_pearson = df_pearson.dropna()

    r, p_value = pearsonr(df_pearson[prix_col], df_pearson["taux_reduction"])

    return df_pearson, r, p_value


def pearson_by_enseigne(df_pearson, prix_col):
    resultats = []

    for enseigne, groupe in df_pearson.groupby("enseigne"):
        if (
            len(groupe) >= 3
            and groupe[prix_col].nunique() > 1
            and groupe["taux_reduction"].nunique() > 1
        ):
            r, p = pearsonr(groupe[prix_col], groupe["taux_reduction"])

            resultats.append(
                {
                    "Enseigne": enseigne,
                    "Nombre de produits": len(groupe),
                    "Pearson (r)": round(r, 4),
                    "P-value": p,
                }
            )

    return pd.DataFrame(resultats)


def kruskal_wallis(df, variable, groupe, min_effectif=1):
    df_kw = df[[variable, groupe]].copy()

    df_kw[variable] = pd.to_numeric(df_kw[variable], errors="coerce")

    df_kw = df_kw.dropna()

    effectifs = df_kw[groupe].value_counts()
    groupes_valides = effectifs[effectifs >= min_effectif].index

    df_kw = df_kw[df_kw[groupe].isin(groupes_valides)]

    groupes = [donnees[variable].values for _, donnees in df_kw.groupby(groupe)]

    h_stat, p_value = kruskal(*groupes)

    return h_stat, p_value


def chi_square(df, variable1, variable2):
    tableau = pd.crosstab(df[variable1], df[variable2])

    pourcentages = (tableau.div(tableau.sum(axis=1), axis=0) * 100).round(2)

    chi2, p_value, ddl, attendus = chi2_contingency(tableau)

    return tableau, pourcentages, chi2, p_value, ddl, attendus


def regression_matiere(df, min_effectif=30):
    df_reg = df[["prix_actuel", "matiere_dominante", "categorie", "enseigne"]].dropna().copy()

    effectifs_matiere = df_reg["matiere_dominante"].value_counts()

    matieres_valides = effectifs_matiere[effectifs_matiere >= min_effectif].index

    df_reg = df_reg[df_reg["matiere_dominante"].isin(matieres_valides)].copy()

    df_reg["log_prix"] = np.log(df_reg["prix_actuel"])

    modele_matiere = smf.ols(
        "log_prix ~ C(matiere_dominante) + C(categorie) + C(enseigne)", data=df_reg
    ).fit()

    return df_reg, modele_matiere

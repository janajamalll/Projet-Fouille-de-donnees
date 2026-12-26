"""Monitor distribution changes between simulated clothing batches."""

from pathlib import Path

import pandas as pd
from scipy.stats import wasserstein_distance

from src.clothing_pipeline.ingest import load_simulation
from src.clothing_pipeline.transform import normalize_dates
from src.clothing_pipeline.validate import PRODUCT_KEY

DRIFT_THRESHOLD = 0.1


def get_batch_keys(data_dir: Path, batch: int) -> pd.DataFrame:
    """Retrieve the unique observation keys of a simulated batch."""
    datasets = load_simulation(data_dir, batch)

    df = pd.concat(datasets.values(), ignore_index=True)
    df = normalize_dates(df)

    return df[PRODUCT_KEY].drop_duplicates()


def split_reference_current(
    df: pd.DataFrame,
    data_dir: Path,
    last_batch: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separate previous observations from the latest integrated batch."""
    current_keys = get_batch_keys(data_dir, last_batch)

    dataset_index = pd.MultiIndex.from_frame(df[PRODUCT_KEY])
    current_index = pd.MultiIndex.from_frame(current_keys)

    current_mask = dataset_index.isin(current_index)
    current = df.loc[current_mask].copy()

    if last_batch == 1:
        reference = df.iloc[0:0].copy()
        return reference, current

    reference_keys = pd.concat(
        [get_batch_keys(data_dir, batch) for batch in range(1, last_batch)],
        ignore_index=True,
    ).drop_duplicates()

    reference_index = pd.MultiIndex.from_frame(reference_keys)

    reference_mask = dataset_index.isin(reference_index) & ~current_mask

    reference = df.loc[reference_mask].copy()

    return reference, current


def numerical_drift(
    reference: pd.Series,
    current: pd.Series,
) -> float | None:
    """Compute the normalized Wasserstein distance."""
    reference = reference.dropna()
    current = current.dropna()

    if reference.empty or current.empty:
        return None

    distance = wasserstein_distance(reference, current)
    scale = max(float(reference.std(ddof=0)), 1.0)

    return float(distance / scale)


def categorical_drift(
    reference: pd.Series,
    current: pd.Series,
) -> float | None:
    """Compute the total variation distance between distributions."""
    reference = reference.dropna()
    current = current.dropna()

    if reference.empty or current.empty:
        return None

    reference_proportions = reference.value_counts(normalize=True)
    current_proportions = current.value_counts(normalize=True)

    reference_proportions, current_proportions = reference_proportions.align(
        current_proportions,
        fill_value=0,
    )

    return float((reference_proportions - current_proportions).abs().sum() / 2)


def drift_result(score: float | None, method: str) -> dict:
    """Build a drift result with its method, score and threshold."""
    return {
        "method": method,
        "score": round(score, 4) if score is not None else None,
        "threshold": DRIFT_THRESHOLD,
        "drifted": score > DRIFT_THRESHOLD if score is not None else None,
    }


def drift_report(
    reference: pd.DataFrame,
    current: pd.DataFrame,
) -> dict:
    """Compare the monitored variables between reference and current data."""
    results = {}

    results["prix_actuel"] = drift_result(
        numerical_drift(
            reference["prix_actuel"],
            current["prix_actuel"],
        ),
        "normalized_wasserstein",
    )

    reference_discounts = reference.loc[
        reference["promotion"].eq(True).fillna(False),
        "taux_reduction",
    ]

    current_discounts = current.loc[
        current["promotion"].eq(True).fillna(False),
        "taux_reduction",
    ]

    results["taux_reduction"] = drift_result(
        numerical_drift(reference_discounts, current_discounts),
        "normalized_wasserstein",
    )

    results["promotion"] = drift_result(
        categorical_drift(
            reference["promotion"],
            current["promotion"],
        ),
        "absolute_proportion_difference",
    )

    for column in ["categorie", "enseigne"]:
        results[column] = drift_result(
            categorical_drift(reference[column], current[column]),
            "total_variation",
        )

    return results

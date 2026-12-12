"""Run the clothing data pipeline."""

import argparse
import logging
from pathlib import Path

import pandas as pd

from src.clothing_pipeline import ingest, transform, validate
from src.clothing_pipeline.config import load_config

logger = logging.getLogger("clothing_pipeline")


def merge_with_existing(new: pd.DataFrame, output_path: Path) -> pd.DataFrame:
    """Integrate new observations without creating duplicates."""
    if output_path.exists():
        existing = pd.read_parquet(output_path)

        existing["tailles_disponibles"] = existing["tailles_disponibles"].apply(list)

        merged = pd.concat([existing, new], ignore_index=True)
    else:
        merged = new

    return (
        merged.drop_duplicates(
            subset=validate.PRODUCT_KEY,
            keep="last",
        )
        .sort_values(validate.PRODUCT_KEY)
        .reset_index(drop=True)
    )


def run(source: str, data_dir: Path, batch: int = 1) -> Path:
    config = load_config()
    data_dir = Path(data_dir)

    # 1. Ingestion
    if source == "frozen":
        datasets = ingest.load_frozen(data_dir)
    elif source == "live":
        datasets = ingest.load_live(data_dir)
    elif source == "simulation":
        datasets = ingest.load_simulation(data_dir, batch)
    else:
        raise ValueError(f"Unknown source: {source}")

    for name, df in datasets.items():
        logger.info("Ingest: %s - %d rows", name, len(df))

    # 2. Raw validation
    datasets = {name: validate.validate_raw(df) for name, df in datasets.items()}

    logger.info("Raw validation passed")

    # 3. Integration and transformation
    df = pd.concat(datasets.values(), ignore_index=True)
    df = transform.remove_duplicates(df)
    df = transform.normalize_dates(df)

    df["tailles_disponibles"] = df["tailles_disponibles"].apply(transform.convertir_tailles)

    df = transform.transform_materials(df)

    logger.info("Transform: %d rows", len(df))

    output_path = data_dir / "processed" / config["pipeline"]["output_name"]

    # 4. Integration with existing data
    if source in ["simulation", "live"]:
        df = merge_with_existing(df, output_path)

    # 5. Final validation
    df = validate.validate_final(df)

    logger.info("Final validation passed")

    # 6. Save
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path, index=False)

    logger.info("Save: %d rows written to %s", len(df), output_path)

    return output_path


def main():
    parser = argparse.ArgumentParser(description="Build the clothing dataset.")

    parser.add_argument(
        "--source",
        choices=["frozen", "live", "simulation"],
        default="frozen",
    )

    parser.add_argument("--batch", type=int, default=1)

    args = parser.parse_args()
    config = load_config()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    run(
        args.source,
        Path(config["pipeline"]["data_dir"]),
        args.batch,
    )


if __name__ == "__main__":
    main()

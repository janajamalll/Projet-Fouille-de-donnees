"""Automate the progressive ingestion of simulated batches."""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path

from src.clothing_pipeline.config import load_config
from src.clothing_pipeline.pipeline import run

logger = logging.getLogger("clothing_pipeline")


def refresh(data_dir: Path) -> None:
    config = load_config()
    data_dir = Path(data_dir)

    state_path = data_dir / "processed" / "refresh_state.json"
    n_batches = config["pipeline"]["simulation_batches"]

    output_path = data_dir / "processed" / config["pipeline"]["output_name"]

    if state_path.exists() != output_path.exists():
        raise RuntimeError("Inconsistent refresh state: the dataset or state file is missing.")

    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        last_batch = state["last_batch"]
    else:
        last_batch = 0

    if last_batch >= n_batches:
        logger.info("All simulated batches have been integrated.")
        return

    if state_path.exists():
        last_refresh = datetime.fromisoformat(state["last_refresh"])

        if last_refresh.date() == datetime.now(UTC).date():
            logger.info("Data has already been refreshed today.")
            return

    next_batch = last_batch + 1

    logger.info("Refreshing data with batch %d/%d", next_batch, n_batches)

    run("simulation", data_dir, batch=next_batch)

    state = {
        "last_batch": next_batch,
        "last_refresh": datetime.now(UTC).isoformat(),
    }

    state_path.write_text(
        json.dumps(state, indent=4),
        encoding="utf-8",
    )

    logger.info("Batch %d successfully integrated", next_batch)


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    config = load_config()
    refresh(Path(config["pipeline"]["data_dir"]))


if __name__ == "__main__":
    main()

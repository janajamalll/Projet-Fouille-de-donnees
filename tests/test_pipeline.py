"""Integration tests for the clothing data pipeline."""

import shutil
import socket
from pathlib import Path

import pandas as pd
import pytest
from pandera.errors import SchemaErrors

from src.clothing_pipeline.config import load_config
from src.clothing_pipeline.pipeline import run
from src.clothing_pipeline.validate import PRODUCT_KEY

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture
def test_data_dir(tmp_path):
    """Copy frozen data into an isolated temporary directory."""
    data_dir = tmp_path / "data"
    shutil.copytree(DATA_DIR / "frozen", data_dir / "frozen")
    return data_dir


@pytest.fixture
def no_network(monkeypatch):
    """Prevent network connections during pipeline tests."""

    def blocked_connection(*args, **kwargs):
        raise AssertionError("Network access is forbidden during tests")

    monkeypatch.setattr(socket.socket, "connect", blocked_connection)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked_connection)
    monkeypatch.setattr(socket, "create_connection", blocked_connection)


def test_frozen_offline(test_data_dir, no_network):
    """Run the frozen pipeline without network access."""
    output_path = run("frozen", test_data_dir)

    assert output_path.exists()

    df = pd.read_parquet(output_path)

    assert len(df) == 6077
    assert len(df.columns) == 14
    assert not df.duplicated(subset=PRODUCT_KEY).any()
    
    
def test_parquet_output(test_data_dir, no_network):
    """Check that the pipeline saves a valid Parquet file."""
    config = load_config()

    output_path = run("frozen", test_data_dir)

    expected_path = (
        test_data_dir / "processed" / config["pipeline"]["output_name"]
    )

    assert output_path == expected_path
    assert output_path.is_file()
    assert output_path.suffix == ".parquet"
    assert output_path.stat().st_size > 0

    df = pd.read_parquet(output_path)

    assert not df.empty
    assert df.shape == (6077, 14)
    

@pytest.mark.parametrize("source", ["frozen", "simulation"])
def test_pipeline_idempotence(test_data_dir, no_network, source):
    """Check that running the same pipeline twice preserves the data."""
    first_path = run(source, test_data_dir, batch=1)
    first_df = pd.read_parquet(first_path)

    second_path = run(source, test_data_dir, batch=1)
    second_df = pd.read_parquet(second_path)

    assert first_path == second_path
    assert len(first_df) == len(second_df)

    pd.testing.assert_frame_equal(first_df, second_df)

    assert not second_df.duplicated(subset=PRODUCT_KEY).any()
    
    
def test_progressive_accumulation(test_data_dir, no_network):
    """Check that the seven batches progressively enrich the dataset."""
    previous_count = 0

    for batch in range(1, 8):
        output_path = run("simulation", test_data_dir, batch=batch)
        df = pd.read_parquet(output_path)

        current_count = len(df)

        assert current_count > previous_count
        assert not df.duplicated(subset=PRODUCT_KEY).any()

        previous_count = current_count

    assert len(df) == 6077
    assert len(df.columns) == 14
    
    
def test_frozen_simulation_equality(test_data_dir, no_network):
    """Check that frozen and simulation produce identical datasets."""
    frozen_path = run("frozen", test_data_dir)
    frozen_df = pd.read_parquet(frozen_path)

    frozen_path.unlink()

    for batch in range(1, 8):
        simulation_path = run("simulation", test_data_dir, batch=batch)

    simulation_df = pd.read_parquet(simulation_path)

    frozen_df = frozen_df.sort_values(PRODUCT_KEY).reset_index(drop=True)
    simulation_df = simulation_df.sort_values(PRODUCT_KEY).reset_index(drop=True)

    pd.testing.assert_frame_equal(frozen_df, simulation_df)
    
    
def test_path_with_spaces_and_accents(tmp_path, no_network):
    """Check that the pipeline supports spaces and accented characters."""
    data_dir = tmp_path / "Données de vêtements"

    shutil.copytree(DATA_DIR / "frozen", data_dir / "frozen")

    output_path = run("frozen", data_dir)

    assert output_path.is_file()

    df = pd.read_parquet(output_path)

    assert df.shape == (6077, 14)
    
    
def test_invalid_data_prevents_save(test_data_dir, no_network):
    """Check that invalid data prevents the final file from being saved."""
    config = load_config()

    csv_path = (
        test_data_dir
        / "frozen"
        / config["pipeline"]["frozen_date"]
        / config["paths"]["pimkie"]
    )

    df = pd.read_csv(csv_path)
    df.loc[0, "prix_actuel"] = -10.0
    df.to_csv(csv_path, index=False)

    with pytest.raises(SchemaErrors):
        run("frozen", test_data_dir)

    output_path = (
        test_data_dir / "processed" / config["pipeline"]["output_name"]
    )

    assert not output_path.exists()
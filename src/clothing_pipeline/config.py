import tomllib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.toml"


def load_config():
    with open(DEFAULT_CONFIG_PATH, "rb") as file:
        return tomllib.load(file)

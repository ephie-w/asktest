"""Configuration loader and validator."""
import yaml
from pathlib import Path
from typing import Dict, Any


class ConfigError(Exception):
    """Configuration loading or validation error."""
    pass


REQUIRED_FIELDS = [
    "google_sheets.sheet_name",
    "google_sheets.column",
    "google_sheets.start_row",
    "api.endpoint",
    "api.method",
    "api.timeout",
    "validation.check_status_code",
    "validation.json_field",
    "validation.valid_values",
    "output.csv_file",
]


def load_config(config_path: str) -> Dict[str, Any]:
    """
    Load and validate YAML configuration file.

    Args:
        config_path: Path to YAML config file

    Returns:
        Configuration dictionary

    Raises:
        ConfigError: If file not found, invalid YAML, or missing required fields
    """
    config_file = Path(config_path)

    if not config_file.exists():
        raise ConfigError(f"Config file not found: {config_path}")

    try:
        with open(config_file, 'r') as f:
            config = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ConfigError(f"Invalid YAML format: {e}")

    # Validate required fields
    for field_path in REQUIRED_FIELDS:
        keys = field_path.split('.')
        value = config
        try:
            for key in keys:
                value = value[key]
        except (KeyError, TypeError):
            raise ConfigError(f"Missing required field: {field_path}")

    # Data source: either xlsx_file or spreadsheet_id
    gs = config.get('google_sheets') or {}
    if not gs.get('xlsx_file') and not gs.get('spreadsheet_id'):
        raise ConfigError(
            "Missing data source: set google_sheets.xlsx_file (path to .xlsx) or google_sheets.spreadsheet_id"
        )

    return config

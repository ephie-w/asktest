import pytest
from config_loader import load_config, ConfigError


def test_load_valid_config(tmp_path):
    """Test loading a valid YAML config file."""
    config_file = tmp_path / "config.yaml"
    config_file.write_text("""
google_sheets:
  spreadsheet_id: "test123"
  sheet_name: "Sheet1"
  column: "A"
  start_row: 2
  end_row: 10
  credentials_file: "creds.json"

api:
  endpoint: "https://api.test.com"
  method: "POST"
  timeout: 30

validation:
  check_status_code: true
  json_field: "answer_text"
  invalid_values:
    - "error message"

output:
  csv_file: "results/output.csv"
""")

    config = load_config(str(config_file))

    assert config["google_sheets"]["spreadsheet_id"] == "test123"
    assert config["api"]["method"] == "POST"
    assert config["validation"]["json_field"] == "answer_text"


def test_load_missing_file():
    """Test error when config file doesn't exist."""
    with pytest.raises(ConfigError, match="Config file not found"):
        load_config("nonexistent.yaml")


def test_load_invalid_yaml(tmp_path):
    """Test error when YAML is malformed."""
    config_file = tmp_path / "bad.yaml"
    config_file.write_text("invalid: yaml: content:")

    with pytest.raises(ConfigError, match="Invalid YAML"):
        load_config(str(config_file))


def test_missing_required_fields(tmp_path):
    """Test error when required fields are missing."""
    config_file = tmp_path / "incomplete.yaml"
    config_file.write_text("""
google_sheets:
  spreadsheet_id: "test123"
""")

    with pytest.raises(ConfigError, match="Missing required field"):
        load_config(str(config_file))

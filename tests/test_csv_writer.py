import pytest
import csv
from pathlib import Path
from csv_writer import write_failures_csv, prepare_output_path


def test_prepare_output_path_with_timestamp():
    """Test output path preparation with timestamp."""
    template = "results/failures_{timestamp}.csv"

    output_path = prepare_output_path(template)

    assert output_path.startswith("results/failures_")
    assert output_path.endswith(".csv")
    assert len(output_path) > len("results/failures_.csv")


def test_write_failures_csv(tmp_path):
    """Test writing failures to CSV."""
    output_file = tmp_path / "failures.csv"

    failures = [
        {
            "row_number": 2,
            "input_value": "test question 1",
            "answer_text": "error message",
            "status_code": 200,
            "error_message": "Response contains invalid value",
            "full_response": '{"answer_text": "error message"}'
        },
        {
            "row_number": 5,
            "input_value": "test question 2",
            "answer_text": None,
            "status_code": 500,
            "error_message": "HTTP status code 500",
            "full_response": "{}"
        }
    ]

    write_failures_csv(failures, str(output_file))

    # Verify file was created
    assert output_file.exists()

    # Verify content
    with open(output_file, 'r') as f:
        reader = csv.DictReader(f)
        rows = list(reader)

        assert len(rows) == 2
        assert rows[0]["row_number"] == "2"
        assert rows[0]["input_value"] == "test question 1"
        assert rows[0]["answer_text"] == "error message"
        assert rows[0]["error_message"] == "Response contains invalid value"

        assert rows[1]["row_number"] == "5"
        assert rows[1]["status_code"] == "500"


def test_write_failures_csv_empty_list(tmp_path):
    """Test writing empty failures list."""
    output_file = tmp_path / "empty.csv"

    write_failures_csv([], str(output_file))

    # File should still be created with header
    assert output_file.exists()

    with open(output_file, 'r') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        assert len(rows) == 0


def test_write_failures_csv_creates_directory(tmp_path):
    """Test that output directory is created if it doesn't exist."""
    output_file = tmp_path / "subdir" / "failures.csv"

    failures = [
        {
            "row_number": 1,
            "input_value": "test",
            "answer_text": "error",
            "status_code": 200,
            "error_message": "test error",
            "full_response": "{}"
        }
    ]

    write_failures_csv(failures, str(output_file))

    assert output_file.exists()
    assert output_file.parent.exists()

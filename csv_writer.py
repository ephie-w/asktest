"""CSV output writer for failure records."""
import csv
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime


def prepare_output_path(template: str) -> str:
    """
    Prepare output file path, replacing {timestamp} with current timestamp.

    Args:
        template: Path template with optional {timestamp} placeholder

    Returns:
        Actual file path with timestamp
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return template.replace("{timestamp}", timestamp)


def write_failures_csv(failures: List[Dict[str, Any]], output_path: str) -> None:
    """
    Write failure records to CSV file.

    Args:
        failures: List of failure records
        output_path: Path to output CSV file
    """
    output_file = Path(output_path)

    # Create directory if it doesn't exist
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # CSV columns
    fieldnames = [
        "row_number",
        "input_value",
        "answer_text",
        "status_code",
        "error_message",
        "full_response"
    ]

    # Write CSV
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for failure in failures:
            writer.writerow({
                "row_number": failure.get("row_number", ""),
                "input_value": failure.get("input_value", ""),
                "answer_text": failure.get("answer_text", ""),
                "status_code": failure.get("status_code", ""),
                "error_message": failure.get("error_message", ""),
                "full_response": failure.get("full_response", "")
            })

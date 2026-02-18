"""Response validation logic."""
from typing import Dict, Any, Optional
from dataclasses import dataclass
import requests


@dataclass
class ValidationResult:
    """Result of response validation."""
    is_valid: bool
    extracted_value: Optional[str]
    status_code: int
    error_message: Optional[str]
    full_response: Optional[Dict[str, Any]] = None


def validate_response(
    response: requests.Response,
    validation_config: Dict[str, Any]
) -> ValidationResult:
    """
    Validate API response against configured rules.

    Args:
        response: HTTP response object
        validation_config: Validation configuration

    Returns:
        ValidationResult with validation outcome
    """
    status_code = response.status_code

    # Check status code
    if validation_config.get("check_status_code") and status_code != 200:
        return ValidationResult(
            is_valid=False,
            extracted_value=None,
            status_code=status_code,
            error_message=f"HTTP status code {status_code}",
            full_response=None
        )

    # Parse JSON response
    try:
        json_data = response.json()
    except (ValueError, requests.exceptions.JSONDecodeError):
        return ValidationResult(
            is_valid=False,
            extracted_value=None,
            status_code=status_code,
            error_message="Invalid JSON response",
            full_response=None
        )

    # Extract target field
    json_field = validation_config["json_field"]
    extracted_value = json_data.get(json_field)

    if extracted_value is None:
        return ValidationResult(
            is_valid=False,
            extracted_value=None,
            status_code=status_code,
            error_message=f"Missing field: {json_field}",
            full_response=json_data
        )

    # Success = answer_text in valid_values; anything else = failure
    valid_values = validation_config.get("valid_values", [])
    if extracted_value not in valid_values:
        return ValidationResult(
            is_valid=False,
            extracted_value=extracted_value,
            status_code=status_code,
            error_message="Response content not in valid_values",
            full_response=json_data
        )

    return ValidationResult(
        is_valid=True,
        extracted_value=extracted_value,
        status_code=status_code,
        error_message=None,
        full_response=json_data
    )

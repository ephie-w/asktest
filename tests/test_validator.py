import pytest
from unittest.mock import Mock
from validator import validate_response, ValidationResult


def test_validate_response_valid():
    """Test validation with valid response."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "answer_text": "This is a valid answer",
        "other": "data"
    }

    validation_config = {
        "check_status_code": True,
        "json_field": "answer_text",
        "invalid_values": ["error message", "unable to provide"]
    }

    result = validate_response(mock_response, validation_config)

    assert result.is_valid is True
    assert result.extracted_value == "This is a valid answer"
    assert result.status_code == 200
    assert result.error_message is None


def test_validate_response_invalid_answer_text():
    """Test validation with invalid answer_text."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "answer_text": "Ask The Australian was unable to provide an answer to this query. Please consider rephrasing or asking a different question."
    }

    validation_config = {
        "check_status_code": True,
        "json_field": "answer_text",
        "invalid_values": [
            "Ask The Australian was unable to provide an answer to this query. Please consider rephrasing or asking a different question."
        ]
    }

    result = validate_response(mock_response, validation_config)

    assert result.is_valid is False
    assert result.extracted_value == "Ask The Australian was unable to provide an answer to this query. Please consider rephrasing or asking a different question."
    assert result.error_message == "Response contains invalid value"


def test_validate_response_bad_status_code():
    """Test validation with non-200 status code."""
    mock_response = Mock()
    mock_response.status_code = 500
    mock_response.json.return_value = {}

    validation_config = {
        "check_status_code": True,
        "json_field": "answer_text",
        "invalid_values": []
    }

    result = validate_response(mock_response, validation_config)

    assert result.is_valid is False
    assert result.status_code == 500
    assert result.error_message == "HTTP status code 500"


def test_validate_response_missing_json_field():
    """Test validation when JSON field is missing."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"other": "data"}

    validation_config = {
        "check_status_code": True,
        "json_field": "answer_text",
        "invalid_values": []
    }

    result = validate_response(mock_response, validation_config)

    assert result.is_valid is False
    assert result.extracted_value is None
    assert result.error_message == "Missing field: answer_text"


def test_validate_response_invalid_json():
    """Test validation when response is not valid JSON."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.side_effect = ValueError("Invalid JSON")
    mock_response.text = "Invalid response"

    validation_config = {
        "check_status_code": True,
        "json_field": "answer_text",
        "invalid_values": []
    }

    result = validate_response(mock_response, validation_config)

    assert result.is_valid is False
    assert result.error_message == "Invalid JSON response"

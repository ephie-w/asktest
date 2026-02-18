import pytest
from unittest.mock import Mock, patch
from api_client import build_api_request, call_api, APIError


def test_build_api_request_with_body():
    """Test building API request with body template."""
    template = {
        "url_params": {},
        "body": {
            "query": "{value}",
            "other": "static"
        }
    }
    config = {
        "endpoint": "https://api.test.com/query",
        "method": "POST",
        "headers": {"Content-Type": "application/json"},
        "request_template": template,
        "timeout": 30
    }

    request = build_api_request("test question", config)

    assert request["url"] == "https://api.test.com/query"
    assert request["method"] == "POST"
    assert request["headers"]["Content-Type"] == "application/json"
    assert request["body"]["query"] == "test question"
    assert request["body"]["other"] == "static"
    assert request["timeout"] == 30


def test_build_api_request_with_url_params():
    """Test building API request with URL parameters."""
    template = {
        "url_params": {"id": "{value}"},
        "body": {}
    }
    config = {
        "endpoint": "https://api.test.com/users",
        "method": "GET",
        "headers": {},
        "request_template": template,
        "timeout": 10
    }

    request = build_api_request("123", config)

    assert request["url"] == "https://api.test.com/users"
    assert request["url_params"]["id"] == "123"
    assert request["method"] == "GET"


def test_call_api_success():
    """Test successful API call."""
    with patch('api_client.requests.request') as mock_request:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"answer": "success"}
        mock_request.return_value = mock_response

        request_params = {
            "url": "https://api.test.com",
            "method": "POST",
            "headers": {},
            "body": {"query": "test"},
            "url_params": {},
            "timeout": 30
        }

        response = call_api(request_params)

        assert response.status_code == 200
        assert response.json() == {"answer": "success"}
        mock_request.assert_called_once()


def test_call_api_timeout():
    """Test API call timeout."""
    with patch('api_client.requests.request') as mock_request:
        import requests
        mock_request.side_effect = requests.Timeout("Request timed out")

        request_params = {
            "url": "https://api.test.com",
            "method": "POST",
            "headers": {},
            "body": {},
            "url_params": {},
            "timeout": 1
        }

        with pytest.raises(APIError, match="Request timed out"):
            call_api(request_params)


def test_call_api_connection_error():
    """Test API call connection error."""
    with patch('api_client.requests.request') as mock_request:
        import requests
        mock_request.side_effect = requests.ConnectionError("Connection failed")

        request_params = {
            "url": "https://api.test.com",
            "method": "POST",
            "headers": {},
            "body": {},
            "url_params": {},
            "timeout": 30
        }

        with pytest.raises(APIError, match="Connection failed"):
            call_api(request_params)

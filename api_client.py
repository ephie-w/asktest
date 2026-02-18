"""API request builder and caller."""
import requests
from typing import Dict, Any


class APIError(Exception):
    """API request error."""
    pass


def build_api_request(value: str, api_config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build API request parameters from configuration template.

    Args:
        value: Cell value to insert into request template
        api_config: API configuration dictionary

    Returns:
        Dictionary with url, method, headers, body, url_params, timeout
    """
    template = api_config.get("request_template", {})

    # Build URL parameters
    url_params = {}
    if "url_params" in template:
        for key, param_template in template["url_params"].items():
            url_params[key] = param_template.replace("{value}", value)

    # Build request body
    body = {}
    if "body" in template:
        body = _replace_placeholders(template["body"], value)

    return {
        "url": api_config["endpoint"],
        "method": api_config["method"],
        "headers": api_config.get("headers", {}),
        "body": body,
        "url_params": url_params,
        "timeout": api_config["timeout"]
    }


def _replace_placeholders(obj: Any, value: str) -> Any:
    """Recursively replace {value} placeholders in nested structures."""
    if isinstance(obj, dict):
        return {k: _replace_placeholders(v, value) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_replace_placeholders(item, value) for item in obj]
    elif isinstance(obj, str):
        return obj.replace("{value}", value)
    else:
        return obj


def call_api(request_params: Dict[str, Any]) -> requests.Response:
    """
    Make HTTP API request.

    Args:
        request_params: Dictionary with url, method, headers, body, url_params, timeout

    Returns:
        Response object

    Raises:
        APIError: If request fails
    """
    try:
        response = requests.request(
            method=request_params["method"],
            url=request_params["url"],
            headers=request_params["headers"],
            json=request_params["body"] if request_params["body"] else None,
            params=request_params["url_params"],
            timeout=request_params["timeout"]
        )
        return response

    except requests.Timeout as e:
        raise APIError(f"Request timed out: {e}")
    except requests.ConnectionError as e:
        raise APIError(f"Connection failed: {e}")
    except requests.RequestException as e:
        raise APIError(f"Request failed: {e}")

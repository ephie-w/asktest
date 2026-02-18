# Google Sheets Authentication: Migrate to gcloud User Credentials

**Date:** 2026-02-18
**Status:** Approved

## Overview

Migrate Google Sheets authentication from service account JSON files to gcloud user credentials using Application Default Credentials (ADC). This simplifies setup by leveraging `gcloud auth login` instead of requiring service account creation and JSON file management.

## Requirements

- Replace service account authentication with gcloud user credentials
- Remove `credentials_file` configuration requirement
- Provide clear error messages when gcloud auth is not configured
- Maintain existing functionality for reading Google Sheets data

## Architecture

### Current State
- Uses `google.oauth2.service_account` to load credentials from JSON file
- Config requires `credentials_file` path pointing to service account JSON
- User must create service account in Google Cloud Console and download credentials

### New State
- Uses `google.auth.default()` to automatically discover credentials
- Credentials come from `gcloud auth login --update-adc`
- No credential file configuration needed
- Authentication happens transparently

### Authentication Flow
1. User runs `gcloud auth login --update-adc` (one-time setup)
2. Application calls `google.auth.default()` to get credentials
3. Auth library automatically handles token refresh
4. Credentials are used with gspread client as before

## Implementation Approach

**Selected: Application Default Credentials**

Using `google.auth.default()` is Google's recommended approach for credential discovery. It automatically:
- Detects credentials from gcloud auth login
- Handles token refresh
- Works with multiple credential sources if needed later
- Follows Google Cloud best practices

**Alternatives considered:**
- Explicit OAuth2 user credentials: More complex, requires manual token refresh
- gcloud CLI subprocess: Token expiration issues, requires gcloud in PATH

## Component Changes

### 1. sheets_reader.py
**Changes:**
- Remove `credentials_file` parameter from `authenticate_gsheets()`
- Replace `service_account.Credentials.from_service_account_file()` with `google.auth.default()`
- Update imports: remove `from google.oauth2 import service_account`, add `import google.auth`
- Add `DefaultCredentialsError` handling

**New function signature:**
```python
def authenticate_gsheets() -> gspread.Client:
    """
    Authenticate with Google Sheets API using Application Default Credentials.

    Returns:
        Authenticated gspread client

    Raises:
        SheetsError: If credentials not found or authentication fails
    """
```

### 2. config_loader.py
**Changes:**
- Remove `"google_sheets.credentials_file"` from `REQUIRED_FIELDS` list

### 3. config.example.yaml
**Changes:**
- Delete `credentials_file: "credentials.json"` line
- Add comment explaining gcloud auth requirement

### 4. README.md
**Changes:**
- Update setup instructions to use `gcloud auth login --update-adc`
- Remove service account setup steps

### 5. tests/test_sheets_reader.py
**Changes:**
- Mock `google.auth.default()` instead of service account methods
- Remove credential file parameter from test calls
- Add test for `DefaultCredentialsError` with helpful error message

## Error Handling

### Authentication Failure Detection
When `google.auth.default()` fails because user hasn't authenticated:
- Exception: `google.auth.exceptions.DefaultCredentialsError`
- Action: Raise `SheetsError` with instructions

### Error Message
```
No gcloud credentials found. Please run: gcloud auth login --update-adc
```

The `--update-adc` flag ensures Application Default Credentials are properly configured.

### Error Handling Code
```python
try:
    credentials, project = google.auth.default(
        scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
    )
    client = gspread.authorize(credentials)
except google.auth.exceptions.DefaultCredentialsError:
    raise SheetsError(
        "No gcloud credentials found. Please run: gcloud auth login --update-adc"
    )
except Exception as e:
    raise SheetsError(f"Authentication failed: {e}")
```

### Existing Error Handling
Keep current error handling for:
- Spreadsheet not found
- Worksheet not found
- Sheet reading failures

## Testing Strategy

### Unit Test Updates

**Mock strategy:**
- Use `@patch('sheets_reader.google.auth.default')` to mock credential discovery
- Mock returns tuple: `(mock_credentials, 'project-id')`

**Test cases:**
1. Successful authentication with ADC
2. No gcloud credentials (DefaultCredentialsError)
3. Generic authentication failure
4. Existing sheet reading tests (no changes needed)

**Example test:**
```python
@patch('sheets_reader.google.auth.default')
def test_authenticate_no_gcloud_auth(mock_auth_default):
    mock_auth_default.side_effect = google.auth.exceptions.DefaultCredentialsError()
    with pytest.raises(SheetsError) as exc_info:
        authenticate_gsheets()
    assert "gcloud auth login --update-adc" in str(exc_info.value)
```

### Integration Testing
No new integration tests needed. Real gcloud authentication would require actual Google Cloud setup, which is beyond unit test scope.

## Dependencies

**No new dependencies required:**
- `google-auth` is already a transitive dependency of `gspread`
- No changes to `requirements.txt` needed

## Migration Impact

**Breaking changes:**
- Users must run `gcloud auth login --update-adc` before using the tool
- Service account JSON files no longer supported
- `credentials_file` configuration field removed

**Migration steps for users:**
1. Install gcloud CLI if not present
2. Run `gcloud auth login --update-adc`
3. Remove `credentials_file` line from config.yaml
4. Tool works as before

## Benefits

1. **Simpler setup**: No service account creation in Google Cloud Console
2. **Better security**: No JSON credential files to manage or accidentally commit
3. **Standard approach**: Uses Google's recommended Application Default Credentials
4. **Token refresh**: Automatic token refresh handled by auth library
5. **Cleaner config**: One less required configuration field

## Risks and Mitigations

**Risk:** Users unfamiliar with gcloud CLI
**Mitigation:** Clear error messages and updated README with setup instructions

**Risk:** gcloud auth token expiration
**Mitigation:** Auth library handles refresh automatically

**Risk:** Breaking change for existing users
**Mitigation:** Clear documentation in README and error messages guide migration

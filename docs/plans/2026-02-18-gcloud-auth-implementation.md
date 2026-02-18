# Google Sheets gcloud Auth Migration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Migrate Google Sheets authentication from service account JSON files to gcloud user credentials using Application Default Credentials.

**Architecture:** Replace `google.oauth2.service_account` with `google.auth.default()` to automatically discover credentials from `gcloud auth login`. Remove credentials file configuration requirement and update all tests to mock the new auth flow.

**Tech Stack:** Python, google-auth, gspread, pytest

---

## Task 1: Update authenticate_gsheets Tests for gcloud Auth

**Files:**
- Modify: `tests/test_sheets_reader.py:6-21`

**Step 1: Write failing test for gcloud auth success**

Update the test to mock `google.auth.default()` instead of service account:

```python
def test_authenticate_gsheets_success():
    """Test successful Google Sheets authentication with gcloud credentials."""
    with patch('sheets_reader.google.auth.default') as mock_auth_default, \
         patch('sheets_reader.gspread.authorize') as mock_authorize:

        mock_credentials = Mock()
        mock_auth_default.return_value = (mock_credentials, 'test-project')
        mock_client = Mock()
        mock_authorize.return_value = mock_client

        client = authenticate_gsheets()

        assert client == mock_client
        mock_auth_default.assert_called_once_with(
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
        )
        mock_authorize.assert_called_once_with(mock_credentials)
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_sheets_reader.py::test_authenticate_gsheets_success -v`
Expected: FAIL with "authenticate_gsheets() takes 1 positional argument but 0 were given" or similar

**Step 3: Write new test for missing gcloud credentials**

Replace the missing file test with a test for missing gcloud auth:

```python
def test_authenticate_gsheets_no_gcloud_credentials():
    """Test error when gcloud auth not configured."""
    with patch('sheets_reader.google.auth.default') as mock_auth_default:
        mock_auth_default.side_effect = google.auth.exceptions.DefaultCredentialsError()

        with pytest.raises(SheetsError, match="gcloud auth login --update-adc"):
            authenticate_gsheets()
```

**Step 4: Add import for DefaultCredentialsError**

Add to imports at top of file:

```python
import google.auth.exceptions
```

**Step 5: Run test to verify it fails**

Run: `pytest tests/test_sheets_reader.py::test_authenticate_gsheets_no_gcloud_credentials -v`
Expected: FAIL - function not yet updated to raise correct error

**Step 6: Commit test changes**

```bash
git add tests/test_sheets_reader.py
git commit -m "test: update authenticate_gsheets tests for gcloud auth"
```

---

## Task 2: Update authenticate_gsheets Implementation

**Files:**
- Modify: `sheets_reader.py:1-39`

**Step 1: Update imports**

Replace service account import with google.auth:

```python
"""Google Sheets data reader."""
import gspread
import google.auth
import google.auth.exceptions
from pathlib import Path
from typing import List, Tuple, Optional
```

**Step 2: Update authenticate_gsheets function signature and implementation**

Replace the entire function:

```python
def authenticate_gsheets() -> gspread.Client:
    """
    Authenticate with Google Sheets API using Application Default Credentials.

    Requires: gcloud auth login --update-adc

    Returns:
        Authenticated gspread client

    Raises:
        SheetsError: If credentials not found or authentication fails
    """
    try:
        scopes = [
            'https://www.googleapis.com/auth/spreadsheets.readonly',
        ]
        credentials, project = google.auth.default(scopes=scopes)
        client = gspread.authorize(credentials)
        return client
    except google.auth.exceptions.DefaultCredentialsError:
        raise SheetsError(
            "No gcloud credentials found. Please run: gcloud auth login --update-adc"
        )
    except Exception as e:
        raise SheetsError(f"Authentication failed: {e}")
```

**Step 3: Run tests to verify they pass**

Run: `pytest tests/test_sheets_reader.py::test_authenticate_gsheets_success tests/test_sheets_reader.py::test_authenticate_gsheets_no_gcloud_credentials -v`
Expected: PASS for both tests

**Step 4: Run all sheets_reader tests**

Run: `pytest tests/test_sheets_reader.py -v`
Expected: All tests PASS

**Step 5: Commit implementation changes**

```bash
git add sheets_reader.py
git commit -m "feat: migrate to gcloud auth using Application Default Credentials"
```

---

## Task 3: Update config_loader to Remove credentials_file Requirement

**Files:**
- Modify: `config_loader.py:12-25`

**Step 1: Update config_loader test expectations**

First check if there are tests that need updating:

Run: `pytest tests/test_config_loader.py -v`
Expected: Tests may fail if they check for credentials_file

**Step 2: Update REQUIRED_FIELDS list**

Remove the credentials_file requirement:

```python
REQUIRED_FIELDS = [
    "google_sheets.spreadsheet_id",
    "google_sheets.sheet_name",
    "google_sheets.column",
    "google_sheets.start_row",
    "api.endpoint",
    "api.method",
    "api.timeout",
    "validation.check_status_code",
    "validation.json_field",
    "validation.invalid_values",
    "output.csv_file",
]
```

**Step 3: Run config loader tests**

Run: `pytest tests/test_config_loader.py -v`
Expected: All tests PASS

**Step 4: Commit config loader changes**

```bash
git add config_loader.py
git commit -m "refactor: remove credentials_file from required config fields"
```

---

## Task 4: Update Configuration Example

**Files:**
- Modify: `config.example.yaml:1-8`

**Step 1: Update config.example.yaml**

Remove credentials_file and add comment:

```yaml
# Google Sheets Configuration
# Note: Requires gcloud authentication. Run: gcloud auth login --update-adc
google_sheets:
  spreadsheet_id: "10_jJ5rJgQP7GY-N765yLpcOm7fxFULzubWlIvZnPeWA"
  sheet_name: "Sheet1"
  column: "A"
  start_row: 2
  end_row: 100  # null for all rows
```

**Step 2: Commit config example changes**

```bash
git add config.example.yaml
git commit -m "docs: update config example for gcloud auth"
```

---

## Task 5: Update README Documentation

**Files:**
- Modify: `README.md:1-27`

**Step 1: Update README setup instructions**

Replace the setup section:

```markdown
# Google Sheets API Validator

Validates API responses using data from Google Sheets.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Install and authenticate with gcloud:
   ```bash
   # Install gcloud CLI (if not already installed)
   # See: https://cloud.google.com/sdk/docs/install

   # Authenticate with your Google account
   gcloud auth login --update-adc
   ```

3. Share your Google Sheet:
   - Open your Google Sheet
   - Click "Share" and add your Google account email with view permissions

4. Configure `config.yaml` with your parameters

5. Run:
   ```bash
   python main.py
   ```

## Configuration

See `config.example.yaml` for configuration options.
```

**Step 2: Commit README changes**

```bash
git add README.md
git commit -m "docs: update README for gcloud auth setup"
```

---

## Task 6: Run Full Test Suite and Verify

**Files:**
- None (verification step)

**Step 1: Run complete test suite**

Run: `pytest tests/ -v`
Expected: All tests PASS

**Step 2: Check for any import errors**

Run: `python -c "from sheets_reader import authenticate_gsheets, read_sheet_data"`
Expected: No errors

**Step 3: Verify no references to old credentials_file parameter**

Run: `grep -r "credentials_file" --include="*.py" .`
Expected: Only found in config.example.yaml comment (if any)

**Step 4: Create final commit if any fixes needed**

If any issues found, fix them and:
```bash
git add .
git commit -m "fix: final cleanup for gcloud auth migration"
```

---

## Testing Checklist

After implementation, verify:
- [ ] All unit tests pass (`pytest tests/ -v`)
- [ ] No import errors in sheets_reader module
- [ ] Config example has no credentials_file field
- [ ] README has gcloud auth instructions
- [ ] No remaining references to service account in code

## Rollback Plan

If migration causes issues:
```bash
git revert HEAD~6..HEAD
```
This will revert all 6 commits made during this implementation.

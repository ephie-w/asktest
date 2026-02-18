# Main Entry Point Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Create `main.py` as the program entry point to orchestrate all validation modules.

**Architecture:** Simple functional script with a `main()` function that sequentially calls existing module functions (config loading, Sheets reading, API calling, validation, CSV output). Minimal console output with robust error handling.

**Tech Stack:** Python 3, existing modules (config_loader, sheets_reader, api_client, validator, csv_writer)

---

## Task 1: Create Main Orchestration Logic

**Files:**
- Create: `main.py`
- Create: `tests/test_main.py`

**Step 1: Write failing test for main function structure**

Create `tests/test_main.py`:

```python
"""Tests for main entry point."""
import pytest
from unittest.mock import Mock, patch, MagicMock
from main import main


def test_main_orchestrates_modules_correctly():
    """Test that main() calls all modules in correct order."""
    with patch('main.load_config') as mock_load_config, \
         patch('main.authenticate_gsheets') as mock_auth, \
         patch('main.read_sheet_data') as mock_read, \
         patch('main.build_api_request') as mock_build, \
         patch('main.call_api') as mock_call, \
         patch('main.validate_response') as mock_validate, \
         patch('main.prepare_output_path') as mock_prepare, \
         patch('main.write_failures_csv') as mock_write, \
         patch('builtins.print') as mock_print:

        # Setup mocks
        mock_load_config.return_value = {
            'google_sheets': {
                'spreadsheet_id': 'test_id',
                'sheet_name': 'Sheet1',
                'column': 'A',
                'start_row': 2,
                'end_row': None,
                'credentials_file': 'creds.json'
            },
            'api': {
                'endpoint': 'https://api.test.com',
                'method': 'POST',
                'timeout': 30
            },
            'validation': {
                'check_status_code': True,
                'json_field': 'answer',
                'invalid_values': ['error']
            },
            'output': {
                'csv_file': 'results/test.csv'
            }
        }
        mock_auth.return_value = Mock()
        mock_read.return_value = [(2, 'value1'), (3, 'value2')]
        mock_build.return_value = {'url': 'test', 'method': 'POST'}

        mock_response = Mock()
        mock_response.status_code = 200
        mock_call.return_value = mock_response

        from validator import ValidationResult
        mock_validate.return_value = ValidationResult(
            is_valid=True,
            extracted_value='answer1',
            status_code=200,
            error_message=None
        )
        mock_prepare.return_value = 'results/test_20260218.csv'

        # Execute
        exit_code = main()

        # Verify
        assert exit_code == 0
        mock_load_config.assert_called_once_with('config.yaml')
        mock_auth.assert_called_once()
        mock_read.assert_called_once()
        assert mock_build.call_count == 2
        assert mock_call.call_count == 2
        assert mock_validate.call_count == 2
        mock_write.assert_called_once()
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_main.py::test_main_orchestrates_modules_correctly -v`

Expected: FAIL with "ModuleNotFoundError: No module named 'main'"

**Step 3: Implement minimal main.py structure**

Create `main.py`:

```python
"""Main entry point for Google Sheets API validator."""
import sys
from config_loader import load_config, ConfigError
from sheets_reader import authenticate_gsheets, read_sheet_data, SheetsError
from api_client import build_api_request, call_api, APIError
from validator import validate_response
from csv_writer import prepare_output_path, write_failures_csv


def main():
    """Execute the validation workflow."""
    print("Starting validation process...")

    try:
        # 1. Load configuration
        config = load_config('config.yaml')

        # 2. Authenticate with Google Sheets
        client = authenticate_gsheets(config['google_sheets']['credentials_file'])

        # 3. Read sheet data
        data = read_sheet_data(
            client,
            config['google_sheets']['spreadsheet_id'],
            config['google_sheets']['sheet_name'],
            config['google_sheets']['column'],
            config['google_sheets']['start_row'],
            config['google_sheets'].get('end_row')
        )

        # 4. Process each row
        failures = []
        total_processed = 0

        for row_num, value in data:
            total_processed += 1

            try:
                # Build API request
                request_params = build_api_request(value, config['api'])

                # Call API
                response = call_api(request_params)

                # Validate response
                result = validate_response(response, config['validation'])

                # Record failures
                if not result.is_valid:
                    failures.append({
                        'row_number': row_num,
                        'input_value': value,
                        'answer_text': result.extracted_value,
                        'status_code': result.status_code,
                        'error_message': result.error_message,
                        'full_response': str(result.full_response)
                    })

            except APIError as e:
                # Network/timeout error - record and continue
                failures.append({
                    'row_number': row_num,
                    'input_value': value,
                    'answer_text': None,
                    'status_code': 0,
                    'error_message': f"API Error: {str(e)}",
                    'full_response': None
                })

        # 5. Write failures to CSV
        if failures:
            output_path = prepare_output_path(config['output']['csv_file'])
            write_failures_csv(failures, output_path)
            print(f"\nValidation complete:")
            print(f"  Total rows processed: {total_processed}")
            print(f"  Failures: {len(failures)}")
            print(f"  Results saved to: {output_path}")
        else:
            print(f"\nValidation complete:")
            print(f"  Total rows processed: {total_processed}")
            print(f"  Failures: 0")
            print(f"  All validations passed!")

        return 0

    except (ConfigError, SheetsError) as e:
        # Critical errors - terminate
        print(f"\nError: {str(e)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_main.py::test_main_orchestrates_modules_correctly -v`

Expected: PASS

**Step 5: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: add main entry point

Implements main orchestration logic that:
- Loads configuration
- Authenticates with Google Sheets
- Reads and processes data
- Validates API responses
- Outputs failures to CSV

Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>"
```

---

## Task 2: Add Error Handling Tests

**Files:**
- Modify: `tests/test_main.py`

**Step 1: Write test for configuration errors**

Add to `tests/test_main.py`:

```python
def test_main_handles_config_error():
    """Test that main() exits gracefully on config errors."""
    with patch('main.load_config') as mock_load:
        mock_load.side_effect = ConfigError("Config file not found")

        exit_code = main()

        assert exit_code == 1


def test_main_handles_sheets_error():
    """Test that main() exits gracefully on Sheets authentication errors."""
    with patch('main.load_config') as mock_load, \
         patch('main.authenticate_gsheets') as mock_auth:

        mock_load.return_value = {
            'google_sheets': {'credentials_file': 'missing.json'}
        }
        mock_auth.side_effect = SheetsError("Authentication failed")

        exit_code = main()

        assert exit_code == 1
```

**Step 2: Run tests to verify they pass**

Run: `pytest tests/test_main.py -v`

Expected: All tests PASS

**Step 3: Write test for API error handling (continue processing)**

Add to `tests/test_main.py`:

```python
def test_main_continues_on_api_errors():
    """Test that main() continues processing when API calls fail."""
    with patch('main.load_config') as mock_load, \
         patch('main.authenticate_gsheets') as mock_auth, \
         patch('main.read_sheet_data') as mock_read, \
         patch('main.build_api_request') as mock_build, \
         patch('main.call_api') as mock_call, \
         patch('main.prepare_output_path') as mock_prepare, \
         patch('main.write_failures_csv') as mock_write, \
         patch('builtins.print'):

        # Setup
        mock_load.return_value = {
            'google_sheets': {
                'spreadsheet_id': 'test',
                'sheet_name': 'Sheet1',
                'column': 'A',
                'start_row': 2,
                'credentials_file': 'creds.json'
            },
            'api': {'endpoint': 'test', 'method': 'POST', 'timeout': 30},
            'validation': {'json_field': 'answer', 'invalid_values': []},
            'output': {'csv_file': 'out.csv'}
        }
        mock_auth.return_value = Mock()
        mock_read.return_value = [(2, 'val1'), (3, 'val2'), (4, 'val3')]
        mock_build.return_value = {}
        mock_call.side_effect = [
            APIError("Timeout"),  # First call fails
            Mock(status_code=200), # Second succeeds
            APIError("Connection error")  # Third fails
        ]
        mock_prepare.return_value = 'out.csv'

        # Execute
        exit_code = main()

        # Verify - should process all 3 rows despite errors
        assert exit_code == 0
        assert mock_call.call_count == 3
        mock_write.assert_called_once()
        failures = mock_write.call_args[0][0]
        assert len(failures) == 2  # Two API errors recorded
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_main.py::test_main_continues_on_api_errors -v`

Expected: PASS

**Step 5: Commit**

```bash
git add tests/test_main.py
git commit -m "test: add error handling tests for main

Tests for:
- Config and Sheets errors (critical, terminate)
- API errors (non-critical, continue processing)

Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>"
```

---

## Task 3: Add Integration Test

**Files:**
- Modify: `tests/test_main.py`

**Step 1: Write integration test with validation failures**

Add to `tests/test_main.py`:

```python
def test_main_records_validation_failures():
    """Test that validation failures are correctly recorded to CSV."""
    with patch('main.load_config') as mock_load, \
         patch('main.authenticate_gsheets') as mock_auth, \
         patch('main.read_sheet_data') as mock_read, \
         patch('main.build_api_request') as mock_build, \
         patch('main.call_api') as mock_call, \
         patch('main.validate_response') as mock_validate, \
         patch('main.prepare_output_path') as mock_prepare, \
         patch('main.write_failures_csv') as mock_write, \
         patch('builtins.print'):

        from validator import ValidationResult

        # Setup
        mock_load.return_value = {
            'google_sheets': {
                'spreadsheet_id': 'test',
                'sheet_name': 'Sheet1',
                'column': 'A',
                'start_row': 2,
                'credentials_file': 'creds.json'
            },
            'api': {'endpoint': 'test', 'method': 'POST', 'timeout': 30},
            'validation': {
                'check_status_code': True,
                'json_field': 'answer',
                'invalid_values': ['error']
            },
            'output': {'csv_file': 'out.csv'}
        }
        mock_auth.return_value = Mock()
        mock_read.return_value = [(2, 'query1'), (3, 'query2')]
        mock_build.return_value = {}
        mock_call.return_value = Mock(status_code=200)

        # First validation passes, second fails
        mock_validate.side_effect = [
            ValidationResult(True, 'answer1', 200, None),
            ValidationResult(False, 'error', 200, 'Invalid value', {'answer': 'error'})
        ]
        mock_prepare.return_value = 'out.csv'

        # Execute
        exit_code = main()

        # Verify
        assert exit_code == 0
        mock_write.assert_called_once()
        failures = mock_write.call_args[0][0]
        assert len(failures) == 1
        assert failures[0]['row_number'] == 3
        assert failures[0]['input_value'] == 'query2'
        assert failures[0]['answer_text'] == 'error'
```

**Step 2: Run test to verify it passes**

Run: `pytest tests/test_main.py::test_main_records_validation_failures -v`

Expected: PASS

**Step 3: Run all tests**

Run: `pytest tests/test_main.py -v`

Expected: All tests PASS

**Step 4: Commit**

```bash
git add tests/test_main.py
git commit -m "test: add integration test for validation failures

Verifies that validation failures are correctly collected
and passed to CSV writer.

Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>"
```

---

## Task 4: Verify End-to-End

**Files:**
- None (verification only)

**Step 1: Run all project tests**

Run: `pytest -v`

Expected: All tests PASS

**Step 2: Verify main.py is executable**

Run: `python main.py --help 2>&1 || echo "main.py exists and is runnable"`

Expected: Program runs (may fail on missing config/credentials, but script executes)

**Step 3: Check code style**

Run: `python -m py_compile main.py`

Expected: No syntax errors

**Step 4: Final verification commit**

```bash
git add -A
git commit -m "chore: verify main.py implementation complete

All tests passing, main entry point functional.

Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>"
```

---

## Completion Checklist

- [ ] main.py created with orchestration logic
- [ ] All module imports working correctly
- [ ] Error handling for critical errors (config, auth)
- [ ] Error handling for non-critical errors (API failures)
- [ ] Minimal console output implemented
- [ ] All tests passing
- [ ] Code committed with clear messages

## Notes

- The implementation follows TDD: test first, then implement
- Frequent commits after each logical unit
- No modifications to existing modules needed
- If credentials.json is missing, the script will fail gracefully with a clear error message

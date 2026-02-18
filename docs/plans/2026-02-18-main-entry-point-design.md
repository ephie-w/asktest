# Main Entry Point Design

## Overview

Create `main.py` as the program entry point to orchestrate all existing modules and execute the complete validation workflow.

## Context

All functional modules are already implemented:
- [config_loader.py](config_loader.py) - Configuration loading
- [sheets_reader.py](sheets_reader.py) - Google Sheets data reading
- [api_client.py](api_client.py) - API request building and execution
- [validator.py](validator.py) - Response validation
- [csv_writer.py](csv_writer.py) - CSV output generation

The project lacks only the main entry point to combine these modules.

## Requirements

- Minimal console output: start message, completion statistics only
- Continue processing on individual row errors (network failures, timeouts)
- Terminate on critical errors (missing credentials, invalid config)
- Use existing module functions without modification

## Design

### Approach

Simple functional script with a single `main()` function that sequentially calls existing module functions.

**Selected over alternatives:**
- OOP Pipeline class (unnecessary complexity)
- CLI argument parsing (config.yaml provides sufficient flexibility)

### Execution Flow

```
1. Load config.yaml
2. Authenticate with Google Sheets API
3. Read sheet data (rows with values)
4. For each row:
   a. Build API request from template
   b. Call API endpoint
   c. Validate response
   d. If validation fails or error occurs, add to failures list
5. Prepare output file path (with timestamp)
6. Write failures to CSV
7. Print summary statistics
```

### Error Handling Strategy

**Critical errors (terminate immediately):**
- Configuration file missing or invalid
- Google Sheets authentication failure
- Spreadsheet access denied

**Non-critical errors (log and continue):**
- Individual API request failures (timeout, connection error)
- Validation failures (invalid response values)
- JSON parsing errors

### Output Behavior

**Console output:**
- On start: "Starting validation process..."
- On completion: Statistics summary
  - Total rows processed
  - Failures count
  - Output file path

**CSV output:**
- Only failed validations written to file
- Uses timestamped filename from config
- Fields: row_number, input_value, answer_text, status_code, error_message, full_response

### Implementation Details

**Module imports:**
```python
from config_loader import load_config, ConfigError
from sheets_reader import authenticate_gsheets, read_sheet_data, SheetsError
from api_client import build_api_request, call_api, APIError
from validator import validate_response
from csv_writer import prepare_output_path, write_failures_csv
```

**Error handling pattern:**
- Critical errors: catch, print error message, exit with code 1
- API errors: catch in loop, create failure record with error message, continue
- Validation failures: check result.is_valid, add to failures if False

**Progress tracking:**
- Simple counter for total rows processed
- List to accumulate failure records

## Code Structure

```python
def main():
    print("Starting validation process...")

    # 1. Load config (terminate on error)
    # 2. Authenticate (terminate on error)
    # 3. Read sheet data (terminate on error)

    failures = []
    total_processed = 0

    # 4. Process each row
    for row_num, value in data:
        total_processed += 1
        try:
            # Build request
            # Call API
            # Validate response
            # If invalid, append to failures
        except APIError as e:
            # Network/timeout error - add to failures and continue
            failures.append(...)

    # 5. Prepare output path
    # 6. Write CSV
    # 7. Print statistics

if __name__ == "__main__":
    main()
```

## Success Criteria

- Script successfully orchestrates all modules
- Handles both critical and non-critical errors appropriately
- Produces expected CSV output for failures
- Provides clear summary statistics on completion

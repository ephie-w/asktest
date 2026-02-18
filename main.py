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

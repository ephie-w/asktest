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
        # First validation passes, second fails to trigger CSV write
        mock_validate.side_effect = [
            ValidationResult(
                is_valid=True,
                extracted_value='answer1',
                status_code=200,
                error_message=None
            ),
            ValidationResult(
                is_valid=False,
                extracted_value='error',
                status_code=200,
                error_message='Invalid value'
            )
        ]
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

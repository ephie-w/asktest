"""Google Sheets data reader."""
import gspread
from google.oauth2 import service_account
from pathlib import Path
from typing import List, Tuple, Optional


class SheetsError(Exception):
    """Google Sheets operation error."""
    pass


def authenticate_gsheets(credentials_file: str) -> gspread.Client:
    """
    Authenticate with Google Sheets API.

    Args:
        credentials_file: Path to service account credentials JSON

    Returns:
        Authenticated gspread client

    Raises:
        SheetsError: If credentials file not found or authentication fails
    """
    if not Path(credentials_file).exists():
        raise SheetsError(f"Credentials file not found: {credentials_file}")

    try:
        scopes = [
            'https://www.googleapis.com/auth/spreadsheets.readonly',
        ]
        credentials = service_account.Credentials.from_service_account_file(
            credentials_file, scopes=scopes
        )
        client = gspread.authorize(credentials)
        return client
    except Exception as e:
        raise SheetsError(f"Authentication failed: {e}")


def read_sheet_data(
    client: gspread.Client,
    spreadsheet_id: str,
    sheet_name: str,
    column: str,
    start_row: int,
    end_row: Optional[int] = None
) -> List[Tuple[int, str]]:
    """
    Read data from a specific column in Google Sheets.

    Args:
        client: Authenticated gspread client
        spreadsheet_id: Google Sheets spreadsheet ID
        sheet_name: Name of the sheet tab
        column: Column letter (A, B, C, etc.) or number (1, 2, 3, etc.)
        start_row: Starting row number (inclusive, 1-indexed)
        end_row: Ending row number (inclusive), None = read to end

    Returns:
        List of tuples: (row_number, cell_value)

    Raises:
        SheetsError: If sheet access fails
    """
    try:
        # Open spreadsheet and worksheet
        spreadsheet = client.open_by_key(spreadsheet_id)
        worksheet = spreadsheet.worksheet(sheet_name)

        # Convert column letter to number if necessary
        if isinstance(column, str) and column.isalpha():
            col_num = ord(column.upper()) - ord('A') + 1
        else:
            col_num = int(column)

        # Get all values in the column
        col_values = worksheet.col_values(col_num)

        # Extract the requested range
        # start_row is 1-indexed, list is 0-indexed
        start_idx = start_row - 1
        end_idx = end_row if end_row is None else end_row

        values = col_values[start_idx:end_idx]

        # Return as (row_number, value) tuples
        return [
            (start_row + i, value)
            for i, value in enumerate(values)
            if value  # Skip empty cells
        ]

    except gspread.exceptions.WorksheetNotFound:
        raise SheetsError(f"Worksheet '{sheet_name}' not found")
    except gspread.exceptions.SpreadsheetNotFound:
        raise SheetsError(f"Spreadsheet '{spreadsheet_id}' not found or no access")
    except Exception as e:
        raise SheetsError(f"Failed to read sheet data: {e}")

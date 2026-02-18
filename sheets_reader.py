"""Google Sheets and local xlsx data reader."""
import logging
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

import gspread
import google.auth
from google.auth.exceptions import DefaultCredentialsError
from google.auth.transport.requests import Request
from google.oauth2 import service_account
import requests
from openpyxl import load_workbook

logger = logging.getLogger(__name__)


class SheetsError(Exception):
    """Google Sheets operation error."""
    pass


# Same scopes as gcloud auth application-default login + gspread (spreadsheets + drive)
SHEETS_SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive',
]
USERINFO_SCOPE = 'https://www.googleapis.com/auth/userinfo.email'


def read_xlsx_data(
    file_path: str,
    sheet_name: str,
    column: str,
    start_row: int,
    end_row: Optional[int] = None,
) -> List[Tuple[int, str]]:
    """
    Read data from a column in a local .xlsx file.

    Args:
        file_path: Path to .xlsx file
        sheet_name: Worksheet name (fallback to first sheet if not found)
        column: Column letter (A, B, C, ...) or number (1-indexed)
        start_row: First row to read (1-indexed)
        end_row: Last row to read (1-indexed), None = read to end

    Returns:
        List of (row_number, cell_value) for non-empty cells
    """
    path = Path(file_path)
    if not path.exists():
        raise SheetsError(f"xlsx file not found: {file_path}")

    if isinstance(column, str) and column.isalpha():
        col_num = ord(column.upper()) - ord('A') + 1
    else:
        col_num = int(column)

    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        if sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
        else:
            logger.warning("Worksheet '%s' not found in xlsx. Using first sheet.", sheet_name)
            ws = wb.worksheets[0]
        result = []
        end = end_row if end_row is not None else (ws.max_row or start_row)
        for row_num in range(start_row, end + 1):
            cell = ws.cell(row=row_num, column=col_num)
            val = cell.value
            if val is not None and str(val).strip():
                result.append((row_num, str(val).strip()))
    finally:
        wb.close()
    return result


def _api_error_detail(exc: Exception) -> str:
    """Extract HTTP/API error detail from exception for clearer diagnostics."""
    # gspread APIError may wrap a response
    if hasattr(exc, 'response') and exc.response is not None:
        r = exc.response
        status = getattr(r, 'status_code', None) or getattr(r, 'status', None)
        text = getattr(r, 'text', None) or getattr(r, 'content', '') or ''
        if hasattr(text, 'decode'):
            text = text.decode('utf-8', errors='replace')
        if status or text:
            return f"HTTP {status}: {text[:500]}" if text else f"HTTP {status}"
    # Chain: real error may be in __cause__ or __context__
    for linked in (getattr(exc, '__cause__', None), getattr(exc, '__context__', None)):
        if linked and linked is not exc:
            detail = _api_error_detail(linked)
            if detail and detail != type(exc).__name__:
                return detail
    for attr in ('content', 'details', 'reason', 'message'):
        val = getattr(exc, attr, None)
        if val and isinstance(val, (str, bytes)):
            return val.decode('utf-8', errors='replace') if isinstance(val, bytes) else val
    return str(exc).strip() or type(exc).__name__


def _get_adc_email() -> Optional[str]:
    """Return the email for current Application Default Credentials, or None."""
    try:
        creds, _ = google.auth.default(scopes=[USERINFO_SCOPE])
        creds.refresh(Request())
        r = requests.get(
            'https://www.googleapis.com/oauth2/v2/userinfo',
            headers={'Authorization': f'Bearer {creds.token}'},
            timeout=5,
        )
        if r.ok:
            return r.json().get('email')
    except Exception:
        pass
    return None


def authenticate_gsheets(credentials_file: Optional[str] = None) -> gspread.Client:
    """
    Authenticate with Google Sheets API.

    - If credentials_file is set and the file exists: use that service account
      JSON (recommended when gcloud ADC is blocked by org policy). Share the
      sheet with the service account email.
    - Otherwise: use Application Default Credentials (gcloud auth
      application-default login).

    Returns:
        Authenticated gspread client

    Raises:
        SheetsError: If credentials not found or authentication fails
    """
    try:
        credentials, _ = google.auth.default(scopes=SHEETS_SCOPES)
        client = gspread.authorize(credentials)
        return client
    except DefaultCredentialsError:
        raise SheetsError(
            "No Application Default Credentials. Run: gcloud auth application-default login"
        )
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
        # Open spreadsheet by URL, then worksheet by name (fallback to first sheet)
        sheet_url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}"
        spreadsheet = client.open_by_url(sheet_url)
        try:
            worksheet = spreadsheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            logger.warning("Worksheet '%s' not found. Using first sheet.", sheet_name)
            worksheet = spreadsheet.sheet1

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

    except gspread.exceptions.SpreadsheetNotFound:
        raise SheetsError(f"Spreadsheet '{spreadsheet_id}' not found or no access")
    except gspread.exceptions.APIError as e:
        detail = _api_error_detail(e)
        raise SheetsError(f"Google Sheets API 错误: {detail}")
    except PermissionError as e:
        adc_email = _get_adc_email()
        detail = str(e).strip() or _api_error_detail(e)
        if adc_email:
            raise SheetsError(
                f"Permission denied. 当前 ADC 账号: {adc_email}。"
                f"API 返回: {detail}。"
                "若账号一致且项目已启用 Sheets API，可能是组织策略限制 API 访问，需联系管理员放行。"
            )
        raise SheetsError(f"Permission denied. {detail}")
    except Exception as e:
        detail = _api_error_detail(e)
        raise SheetsError(f"Failed to read sheet data: {detail}")


def get_input_data(gs_config: Dict[str, Any]) -> List[Tuple[int, str]]:
    """
    Read input rows from xlsx (if configured) or Google Sheets.

    If gs_config has 'xlsx_file' and the file exists, reads from that .xlsx.
    Otherwise uses Google Sheets (spreadsheet_id, credentials, etc.).

    Returns:
        List of (row_number, value) for validation.
    """
    xlsx_file = gs_config.get('xlsx_file')
    if xlsx_file and Path(xlsx_file).exists():
        return read_xlsx_data(
            xlsx_file,
            gs_config['sheet_name'],
            gs_config['column'],
            gs_config['start_row'],
            gs_config.get('end_row'),
        )
    if not gs_config.get('spreadsheet_id'):
        raise SheetsError(
            "Configure google_sheets.xlsx_file (path to .xlsx) or google_sheets.spreadsheet_id for Google Sheets."
        )
    client = authenticate_gsheets(gs_config.get('credentials_file'))
    return read_sheet_data(
        client,
        gs_config['spreadsheet_id'],
        gs_config['sheet_name'],
        gs_config['column'],
        gs_config['start_row'],
        gs_config.get('end_row'),
    )

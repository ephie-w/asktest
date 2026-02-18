import pytest
from unittest.mock import Mock, patch, MagicMock
from sheets_reader import authenticate_gsheets, read_sheet_data, SheetsError


def test_authenticate_gsheets_success():
    """Test successful Google Sheets authentication."""
    with patch('sheets_reader.Path.exists') as mock_exists, \
         patch('sheets_reader.service_account.Credentials.from_service_account_file') as mock_creds, \
         patch('sheets_reader.gspread.authorize') as mock_authorize:

        mock_exists.return_value = True
        mock_creds.return_value = Mock()
        mock_client = Mock()
        mock_authorize.return_value = mock_client

        client = authenticate_gsheets("credentials.json")

        assert client == mock_client
        mock_creds.assert_called_once()
        mock_authorize.assert_called_once()


def test_authenticate_gsheets_missing_file():
    """Test error when credentials file doesn't exist."""
    with pytest.raises(SheetsError, match="Credentials file not found"):
        authenticate_gsheets("nonexistent.json")


def test_read_sheet_data_success():
    """Test reading data from Google Sheets."""
    mock_client = Mock()
    mock_spreadsheet = Mock()
    mock_worksheet = Mock()

    # Mock the chain: client.open_by_key().worksheet()
    mock_client.open_by_key.return_value = mock_spreadsheet
    mock_spreadsheet.worksheet.return_value = mock_worksheet

    # Mock column values
    mock_worksheet.col_values.return_value = ['Header', 'Value1', 'Value2', 'Value3']

    data = read_sheet_data(
        client=mock_client,
        spreadsheet_id="test123",
        sheet_name="Sheet1",
        column="A",
        start_row=2,
        end_row=4
    )

    assert data == [
        (2, 'Value1'),
        (3, 'Value2'),
        (4, 'Value3')
    ]

    mock_client.open_by_key.assert_called_once_with("test123")
    mock_spreadsheet.worksheet.assert_called_once_with("Sheet1")
    mock_worksheet.col_values.assert_called_once_with(1)  # A = column 1


def test_read_sheet_data_with_null_end_row():
    """Test reading to end of sheet when end_row is null."""
    mock_client = Mock()
    mock_spreadsheet = Mock()
    mock_worksheet = Mock()

    mock_client.open_by_key.return_value = mock_spreadsheet
    mock_spreadsheet.worksheet.return_value = mock_worksheet
    mock_worksheet.col_values.return_value = ['Header', 'Value1', 'Value2', 'Value3', 'Value4']

    data = read_sheet_data(
        client=mock_client,
        spreadsheet_id="test123",
        sheet_name="Sheet1",
        column="B",
        start_row=2,
        end_row=None
    )

    assert len(data) == 4
    assert data[0] == (2, 'Value1')
    assert data[-1] == (5, 'Value4')

# Google Sheets API Validator

Validates API responses using data from Google Sheets.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up Google API credentials:
   - Create a service account in Google Cloud Console
   - Download credentials as `credentials.json`
   - Share your Google Sheet with the service account email

3. Configure `config.yaml` with your parameters

4. Run:
   ```bash
   python main.py
   ```

## Configuration

See `config.example.yaml` for configuration options.

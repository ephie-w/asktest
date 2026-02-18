# Google Sheets API Validator

Validates API responses using data from Google Sheets.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Google Sheets 认证二选一：
   - **gcloud ADC**（默认）：`gcloud auth application-default login`，用能打开表格的账号登录。
   - **服务账号**（若 ADC 被组织策略限制）：在 GCP 创建服务账号并下载 JSON 密钥，在 `config.yaml` 中设置 `google_sheets.credentials_file: "credentials.json"`，并把表格共享给该服务账号邮箱。

3. Configure `config.yaml` with your parameters

4. Run:
   ```bash
   python main.py
   ```

## Configuration

See `config.example.yaml` for configuration options.

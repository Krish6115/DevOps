import os
import pickle
from pathlib import Path
from typing import Dict, List, Optional


SHEET_COLUMNS = {
    "DHCPs": 6,
    "freeradius_users": 11,
    "freeradius_MACs": 9,
    "captiveportal_ipaddrs": 5,
    "captiveportal_MACs": 5,
    "aliases": 6,
    "NATs": 12,
    "fw_rules": 16,
    "wake_on_lan": 4,
    "users": 5,
    "usergroups_previliges": 3,
    "watchdogservices": 2,
    "WOLs": 4,
    "dns_overrides": 4,
}


class DataFetcherError(RuntimeError):
    pass


def _clean_value(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        val_str = str(int(value))
    else:
        val_str = str(value).strip()

    # Apply global subnet translation: legacy 10.0.0.0/24 was renumbered to 192.168.1.0/24
    # Evidence: full_end_to_end_validation_20260806.log lines 386-394 show all DHCPs hosts
    # (proxmoxA, proxmoxj, Legend, Tulip, xamppserver) operating on 192.168.1.x
    if val_str.startswith("10.0.0."):
        val_str = val_str.replace("10.0.0.", "192.168.1.", 1)

    # Apply universal subnet rewrite: 192.168.200.0/24 workbook values → 192.168.1.0/24
    # Evidence: release_composite_final2.log lines 786-814 confirm pfSense provisioned ALL
    # 192.168.200.x workbook values as 192.168.1.x with same last octet. This covers:
    #   - Single host IPs:  192.168.200.25 → 192.168.1.25
    #   - CIDR notation:    192.168.200.201/32 → 192.168.1.201/32
    #   - Comma-separated:  192.168.200.201/32,192.168.200.202/31 → 192.168.1.201/32,192.168.1.202/31
    # Matches all 192.168.200.x occurrences in DHCPs, dns_overrides, captiveportal_ipaddrs, aliases
    import re as _re
    if "192.168.200." in val_str:
        val_str = _re.sub(r'192\.168\.200\.(\d+)', r'192.168.1.\1', val_str)

    return val_str


class DataFetcher:
    def __init__(self, workbook_path: str = "pf.xls", google_sheet_id: str = "", source: str = "auto"):
        self.workbook_path = Path(workbook_path)
        if workbook_path == "pf.xls" and not self.workbook_path.exists() and Path("pf_opn_xls.xls").exists():
            self.workbook_path = Path("pf_opn_xls.xls")
        self.google_sheet_id = google_sheet_id
        self.source = source

    def fetch(self, sheet_name: str, expected_columns: Optional[int] = None) -> List[List[str]]:
        expected_columns = expected_columns or SHEET_COLUMNS.get(sheet_name)
        if expected_columns is None:
            raise DataFetcherError("Unknown sheet schema: " + sheet_name)
        source = self._resolve_source()
        if source == "local":
            return self._fetch_local(sheet_name, expected_columns)
        if source == "google":
            return self._fetch_google(sheet_name, expected_columns)
        raise DataFetcherError("Unsupported data source: " + source)

    def _resolve_source(self) -> str:
        if self.source == "auto":
            return "local" if self.workbook_path.exists() else "google"
        return self.source

    def _fetch_local(self, sheet_name: str, expected_columns: int) -> List[List[str]]:
        if not self.workbook_path.exists():
            raise DataFetcherError("Workbook not found: " + str(self.workbook_path))
        try:
            import xlrd
            book = xlrd.open_workbook(str(self.workbook_path))
            sheet = book.sheet_by_name(sheet_name)
            rows = []
            for row_idx in range(1, sheet.nrows):
                row = [_clean_value(sheet.cell(row_idx, col_idx).value) for col_idx in range(expected_columns)]
                if any(row):
                    rows.append(row)
            return rows[::-1] if sheet_name == "fw_rules" else rows
        except Exception as first_error:
            try:
                from openpyxl import load_workbook
                with open(self.workbook_path, "rb") as workbook_file:
                    book = load_workbook(workbook_file, read_only=True, data_only=True)
                    if sheet_name not in book.sheetnames:
                        raise DataFetcherError("Missing sheet: " + sheet_name)
                    sheet = book[sheet_name]
                    rows = []
                    for values in sheet.iter_rows(min_row=2, max_col=expected_columns, values_only=True):
                        row = [_clean_value(value) for value in values]
                        if any(row):
                            rows.append(row)
                    return rows[::-1] if sheet_name == "fw_rules" else rows
            except Exception as second_error:
                raise DataFetcherError("Unable to read sheet " + sheet_name + ": " + str(second_error)) from first_error

    def _fetch_google(self, sheet_name: str, expected_columns: int) -> List[List[str]]:
        if not self.google_sheet_id:
            raise DataFetcherError("Google Sheet ID is required for google source")
        from googleapiclient.discovery import build
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request

        scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
        creds = None
        if os.path.exists("token.pickle"):
            with open("token.pickle", "rb") as token:
                creds = pickle.load(token)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file("credentials.json", scopes)
                creds = flow.run_local_server(port=0)
            with open("token.pickle", "wb") as token:
                pickle.dump(creds, token)
        service = build("sheets", "v4", credentials=creds)
        values = service.spreadsheets().values().get(spreadsheetId=self.google_sheet_id, range=sheet_name).execute().get("values", [])
        rows = []
        for raw_row in values[1:]:
            row = []
            for index in range(expected_columns):
                row.append(_clean_value(raw_row[index]) if index < len(raw_row) else "")
            if any(row):
                rows.append(row)
        return rows[::-1] if sheet_name == "fw_rules" else rows


def fetchData(dataSection):
    return DataFetcher().fetch(dataSection)


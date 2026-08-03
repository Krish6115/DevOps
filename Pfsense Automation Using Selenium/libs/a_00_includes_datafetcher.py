"""
a_00_includes_datafetcher — Load tabular data from a local XLS file or Google Sheets.

Supports two data sources:
  - Local:  Place pf.xls in the project root and the script auto-selects it.
  - Online: Provide a Google Sheets spreadsheet ID and OAuth2 credentials.json
            (copy credentials.example.json → credentials.json and fill in values).

The spreadsheet must have named sheets matching the section names used in fetchData().
"""

from __future__ import print_function

import os
import pickle


try:
    localOrOnline
except NameError:
    if os.path.exists('pf.xls'):
        localOrOnline = "local"
        xlsfilename = "pf.xls"
    else:
        while True:
            localOrOnline = input('Source of data (Local / Online) [L/O] ? ( Default: [O] ): ')
            localOrOnline = localOrOnline.upper()
            if localOrOnline and (localOrOnline == "L" or localOrOnline == "O"):
                localOrOnline = "local" if localOrOnline == "L" else "online"
                break
            elif not localOrOnline:
                localOrOnline = "online"
                break
            else:
                print("Invalid input found, try again")

        if localOrOnline == "local":
            xlsfilename = input('Enter excel filename to read: ')

try:
    actionTaken
except NameError:
    actionTaken = "update"


def fetchData(dataSection):
    """Fetch rows from the given sheet/tab name and return as a list of lists."""
    dataArr = []

    column_counts = {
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
    num_cols = column_counts.get(dataSection, 6)

    if localOrOnline == "local":
        import xlrd
        from xlrd.biffh import XLRDError

        path = xlsfilename
        try:
            book = xlrd.open_workbook(path)
            sheet = book.sheet_by_name(dataSection)
            for row_idx in range(1, sheet.nrows):
                rowData = []
                for col_idx in range(0, num_cols):
                    dataVal = sheet.cell(row_idx, col_idx).value
                    if type(dataVal) is float:
                        dataVal = repr(dataVal).split(".")[0]
                    dataVal = str(dataVal).strip()
                    rowData.append(dataVal)
                if any(rowData):
                    dataArr.append(rowData)
        except XLRDError:
            from openpyxl import load_workbook

            with open(path, "rb") as workbookFile:
                book = load_workbook(workbookFile, read_only=True, data_only=True)
                sheet = book[dataSection]
                for row in sheet.iter_rows(min_row=2, max_col=num_cols, values_only=True):
                    rowData = []
                    for dataVal in row:
                        if dataVal is None:
                            dataVal = ""
                        elif type(dataVal) is float:
                            dataVal = repr(dataVal).split(".")[0]
                        dataVal = str(dataVal).strip()
                        rowData.append(dataVal)
                    if any(rowData):
                        dataArr.append(rowData)

    elif localOrOnline == "online":
        from googleapiclient.discovery import build
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request

        scopes = ['https://www.googleapis.com/auth/spreadsheets.readonly']
        # Replace with your Google Sheets spreadsheet ID
        sample_spreadsheet_id = 'YOUR_SPREADSHEET_ID'
        sample_range_name = dataSection

        creds = None
        if os.path.exists('token.pickle'):
            with open('token.pickle', 'rb') as token:
                creds = pickle.load(token)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file('credentials.json', scopes)
                creds = flow.run_local_server(port=0)
            with open('token.pickle', 'wb') as token:
                pickle.dump(creds, token)

        service = build('sheets', 'v4', credentials=creds)
        sheet = service.spreadsheets()
        result = sheet.values().get(
            spreadsheetId=sample_spreadsheet_id,
            range=sample_range_name
        ).execute()
        values = result.get('values', [])

        if not values:
            dataArr.append("")
        else:
            values = values[1:]
            for row in values:
                rowData = []
                for col_idx in range(0, num_cols):
                    if col_idx < len(row):
                        dataVal = row[col_idx]
                        if type(dataVal) is float:
                            dataVal = repr(dataVal).split(".")[0]
                        dataVal = dataVal.strip()
                        rowData.append(dataVal)
                    else:
                        rowData.append("")
                dataArr.append(rowData)

    print(len(dataArr))
    if dataSection == "fw_rules":
        dataArr = dataArr[::-1]
    print(len(dataArr))
    return dataArr

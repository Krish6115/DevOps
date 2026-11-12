#import re
#import configparser
#import time
from __future__ import print_function

import pickle
import os.path


#from selenium.webdriver.common.keys import Keys
#from selenium.webdriver.support.ui import Select
#from selenium.webdriver.common.by import By
#from selenium.webdriver.support import expected_conditions as ec

#from libs.a_00_includes_config import *
#from libs.a_00_includes_driver import *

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
            if (localOrOnline and (localOrOnline == "L" or localOrOnline == "O")):
                if localOrOnline == "L":
                    localOrOnline = "local"
                elif localOrOnline == "O":
                    localOrOnline = "online"
                break
            elif not localOrOnline:
                localOrOnline = "online"
                break
            else:
                print ("Invalid input found, try again")

        if localOrOnline == "local":
            xlsfilename = input('Enter excel filename to read: ')

try:
    actionTaken
except NameError:
    actionTaken = "update"



def fetchData(dataSection):
    dataArr=[]


    if dataSection == "DHCPs":
        num_cols = 6
    if dataSection == "freeradius_users":
        num_cols = 11
    elif dataSection == "freeradius_MACs":
        num_cols = 9
    elif dataSection == "captiveportal_ipaddrs":
        num_cols = 5
    elif dataSection == "captiveportal_MACs":
        num_cols = 5
    elif dataSection == "aliases":
        num_cols = 6
    elif dataSection == "NATs":
        num_cols = 12
    elif dataSection == "fw_rules":
        num_cols = 16
    elif dataSection == "wake_on_lan":
        num_cols = 4
    elif dataSection == "users":
        num_cols = 5
    elif dataSection == "usergroups_previliges":
        num_cols = 3
    elif dataSection == "watchdogservices":
        num_cols = 2
    elif dataSection == "WOLs":
        num_cols = 4
    elif dataSection == "dns_overrides":
        num_cols = 4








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
        sample_spreadsheet_id = '11EyVXJ9kScG4Sa5sB5rn4OZFBQyNrNFk6R_LfpNM1hE'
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
        result = sheet.values().get(spreadsheetId=sample_spreadsheet_id, range=sample_range_name).execute()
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

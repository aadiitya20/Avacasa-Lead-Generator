import os
from src.sheets_manager import SheetsManager
from dotenv import load_dotenv

load_dotenv()
try:
    sm = SheetsManager()
    result = sm.sheet.values().get(spreadsheetId=sm.sheet_id, range="Sheet1!A1:Z1").execute()
    headers = result.get('values', [[]])[0]
    print(f"Headers: {headers}")
except Exception as e:
    print(f"Error: {e}")

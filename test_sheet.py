import os
from src.sheets_manager import SheetsManager
from dotenv import load_dotenv

load_dotenv()
try:
    sm = SheetsManager()
    result = sm.sheet.values().get(spreadsheetId=sm.sheet_id, range="Sheet1!A:K").execute()
    values = result.get('values', [])
    print(f"Total rows found in Sheet1: {len(values)}")
    if values:
        print("Last row:")
        print(values[-1])
except Exception as e:
    print(f"Error: {e}")

import os
from src.sheets_manager import SheetsManager
from dotenv import load_dotenv

load_dotenv()
try:
    sm = SheetsManager()
    sheet_metadata = sm.sheet.get(spreadsheetId=sm.sheet_id).execute()
    for s in sheet_metadata['sheets']:
        print("SHEET_NAME:", s['properties']['title'])
except Exception as e:
    print(f"Error: {e}")

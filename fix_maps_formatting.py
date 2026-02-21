import os
from src.sheets_manager import SheetsManager
from dotenv import load_dotenv

load_dotenv()
try:
    sm = SheetsManager()
    
    sheet_metadata = sm.sheet.get(spreadsheetId=sm.sheet_id).execute()
    maps_sheet_id = next(s['properties']['sheetId'] for s in sheet_metadata['sheets'] if s['properties']['title'] == 'MapsLeads')

    requests = [
        {
            "autoResizeDimensions": {
                "dimensions": {
                    "sheetId": maps_sheet_id,
                    "dimension": "COLUMNS",
                    "startIndex": 0,
                    "endIndex": 7
                }
            }
        },
        {
            "repeatCell": {
                "range": {
                    "sheetId": maps_sheet_id,
                    "startRowIndex": 1,
                    "endRowIndex": 2000,
                    "startColumnIndex": 0,
                    "endColumnIndex": 7
                },
                "cell": {
                    "userEnteredFormat": {
                        "wrapStrategy": "CLIP",
                        "verticalAlignment": "TOP"
                    }
                },
                "fields": "userEnteredFormat(wrapStrategy,verticalAlignment)"
            }
        }
    ]
    
    sm.sheet.batchUpdate(spreadsheetId=sm.sheet_id, body={"requests": requests}).execute()
    print("Successfully resized columns and fixed wrapping in MapsLeads!")
    
except Exception as e:
    print(f"Error: {e}")

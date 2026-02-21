import os
from src.sheets_manager import SheetsManager
from dotenv import load_dotenv

load_dotenv()
try:
    sm = SheetsManager()
    
    # 1. Clear the sheet
    sm.sheet.values().clear(spreadsheetId=sm.sheet_id, range="'Linkedin Leads'!A:K").execute()
    
    # 2. Write Headers
    headers = [
        "Company Name", "Company Size", "Person Position", "First Name", 
        "Last Name", "Email", "Phone Number", "Company Description", 
        "Person Description", "LinkedIn URL"
    ]
    
    body = {'values': [headers]}
    sm.sheet.values().update(
        spreadsheetId=sm.sheet_id, range="'Linkedin Leads'!A1",
        valueInputOption="USER_ENTERED", body=body).execute()
        
    # 3. Apply formatting
    sheet_metadata = sm.sheet.get(spreadsheetId=sm.sheet_id).execute()
    sheet_id = next(s['properties']['sheetId'] for s in sheet_metadata['sheets'] if s['properties']['title'] == 'Linkedin Leads')

    requests = [
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": 1,
                    "startColumnIndex": 0,
                    "endColumnIndex": 10
                },
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.2, "green": 0.2, "blue": 0.4},
                        "textFormat": {
                            "foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0},
                            "bold": True,
                            "fontSize": 12
                        },
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {
                        "frozenRowCount": 1
                    }
                },
                "fields": "gridProperties.frozenRowCount"
            }
        },
        {
            "autoResizeDimensions": {
                "dimensions": {
                    "sheetId": sheet_id,
                    "dimension": "COLUMNS",
                    "startIndex": 0,
                    "endIndex": 10
                }
            }
        },
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 1,
                    "endRowIndex": 2000,
                    "startColumnIndex": 0,
                    "endColumnIndex": 10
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
    print("Successfully formatted Sheet1 with new headers!")
    
except Exception as e:
    print(f"Error: {e}")

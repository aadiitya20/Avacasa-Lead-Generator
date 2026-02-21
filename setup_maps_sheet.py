import os
from src.sheets_manager import SheetsManager
from dotenv import load_dotenv

load_dotenv()
try:
    sm = SheetsManager()
    
    # 1. Try to add the new sheet
    try:
        add_sheet_request = {
            "addSheet": {
                "properties": {
                    "title": "MapsLeads"
                }
            }
        }
        sm.sheet.batchUpdate(
            spreadsheetId=sm.sheet_id,
            body={"requests": [add_sheet_request]}
        ).execute()
        print("Created MapsLeads tab.")
    except Exception as e:
        if "already exists" in str(e):
            print("MapsLeads tab already exists. Clearing it...")
            sm.sheet.values().clear(spreadsheetId=sm.sheet_id, range="MapsLeads!A:G").execute()
        else:
            raise e

    # 2. Write Headers
    headers = [
        "Business Name", "Address", "Phone", "Website", "Rating", 
        "Total Reviews", "Business Type"
    ]
    
    body = {'values': [headers]}
    sm.sheet.values().update(
        spreadsheetId=sm.sheet_id, range="MapsLeads!A1",
        valueInputOption="USER_ENTERED", body=body).execute()
        
    # 3. Apply formatting
    # Fetch the sheetId for "MapsLeads"
    sheet_metadata = sm.sheet.get(spreadsheetId=sm.sheet_id).execute()
    maps_sheet_id = next(s['properties']['sheetId'] for s in sheet_metadata['sheets'] if s['properties']['title'] == 'MapsLeads')

    requests = [
        {
            "repeatCell": {
                "range": {
                    "sheetId": maps_sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": 1,
                    "startColumnIndex": 0,
                    "endColumnIndex": 7
                },
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.2, "green": 0.4, "blue": 0.2},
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
                    "sheetId": maps_sheet_id,
                    "gridProperties": {
                        "frozenRowCount": 1
                    }
                },
                "fields": "gridProperties.frozenRowCount"
            }
        }
    ]
    
    sm.sheet.batchUpdate(spreadsheetId=sm.sheet_id, body={"requests": requests}).execute()
    
    print("Successfully formatted MapsLeads!")
    
except Exception as e:
    print(f"Error: {e}")

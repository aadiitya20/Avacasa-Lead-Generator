import os
from google.oauth2 import service_account
from googleapiclient.discovery import build
import json
from typing import List, Dict, Any

SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

class SheetsManager:
    def __init__(self, sheet_id: str = None, credentials_path: str = "credentials.json"):
        self.sheet_id = sheet_id or os.getenv("GOOGLE_SHEET_ID")
        if not self.sheet_id:
             raise ValueError("GOOGLE_SHEET_ID is missing from environment variables.")
        
        if not os.path.exists(credentials_path):
             raise FileNotFoundError(f"Google Service Account credentials not found at {credentials_path}")
             
        creds = service_account.Credentials.from_service_account_file(
                credentials_path, scopes=SCOPES)
        self.service = build('sheets', 'v4', credentials=creds)
        self.sheet = self.service.spreadsheets()

    def get_existing_profiles(self, range_name: str = "Sheet1!A:A") -> set:
        """
        Fetches the 'Profile Url' column to deduplicate leads before scraping/processing.
        Assumes Profile Url is the first column (A).
        """
        try:
             result = self.sheet.values().get(spreadsheetId=self.sheet_id, range=range_name).execute()
             values = result.get('values', [])
             if not values:
                  return set()
             # Flatten list of lists and remove header if present
             urls = {row[0] for row in values if row and row[0]}
             urls.discard("Profile Url") # remove header
             return urls
        except Exception as e:
             print(f"Error fetching existing profiles: {e}")
             return set()

    def create_linkedin_sheet(self, base_title: str) -> str:
        """
        Creates a new sheet tab with a unique name based on base_title, applies
        formatting and headers, and returns the final assigned sheet title.
        """
        sheet_metadata = self.sheet.get(spreadsheetId=self.sheet_id).execute()
        existing_titles = [s['properties']['title'] for s in sheet_metadata['sheets']]
        
        final_title = base_title
        counter = 1
        while final_title in existing_titles:
            final_title = f"{base_title} ({counter})"
            counter += 1
            
        requests = [{
            "addSheet": {
                "properties": {"title": final_title}
            }
        }]
        
        response = self.sheet.batchUpdate(spreadsheetId=self.sheet_id, body={"requests": requests}).execute()
        new_sheet_id = response['replies'][0]['addSheet']['properties']['sheetId']
        
        # Add headers
        headers = [
            "Fit Score", "Company Name", "Company Size", "Company Tagline", 
            "Person Position", "First Name", "Last Name", "Email", 
            "Phone Number", "Case Study Hook", "Drafted Email", "Company Description", "Person Description", "Profile URL"
        ]
        
        body = {'values': [headers]}
        self.sheet.values().update(
            spreadsheetId=self.sheet_id, range=f"'{final_title}'!A1",
            valueInputOption="USER_ENTERED", body=body).execute()
            
        # Format
        format_requests = [
            {
                "repeatCell": {
                    "range": {"sheetId": new_sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 14},
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 0.2, "green": 0.2, "blue": 0.4},
                            "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 12},
                            "horizontalAlignment": "CENTER"
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
                }
            },
            {
                "updateSheetProperties": {
                    "properties": {"sheetId": new_sheet_id, "gridProperties": {"frozenRowCount": 1}},
                    "fields": "gridProperties.frozenRowCount"
                }
            },
            {
                "autoResizeDimensions": {
                    "dimensions": {"sheetId": new_sheet_id, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 14}
                }
            },
            {
                "repeatCell": {
                    "range": {"sheetId": new_sheet_id, "startRowIndex": 1, "endRowIndex": 2000, "startColumnIndex": 0, "endColumnIndex": 14},
                    "cell": {
                        "userEnteredFormat": {"wrapStrategy": "CLIP", "verticalAlignment": "TOP"}
                    },
                    "fields": "userEnteredFormat(wrapStrategy,verticalAlignment)"
                }
            }
        ]
        
        self.sheet.batchUpdate(spreadsheetId=self.sheet_id, body={"requests": format_requests}).execute()
        return final_title

    def append_leads_batch(self, leads_data: List[Dict[str, Any]], range_name: str = "'Linkedin Leads'!A:N"):
        """
        Appends multiple rows to the Google Sheet in a single network call.
        """
        if not leads_data: return
        
        all_row_values = []
        
        for lead_data in leads_data:
            profile_url = lead_data.get('linkedinUrl') or lead_data.get('url', '')
            fit_score = lead_data.get('fit_score', '')
            company_tagline = lead_data.get('company_tagline', '')
            growth_angle = lead_data.get('growth_angle', '')
            drafted_email = lead_data.get('drafted_email', '')
            
            first_name = lead_data.get('firstName', '')
            last_name = lead_data.get('lastName', '')
            
            emails = lead_data.get('emails', [])
            email = emails[0].get('email', '') if emails else ''
            
            phone_numbers = lead_data.get('phoneNumbers', [])
            phone = phone_numbers[0].get('number', '') if phone_numbers else ''
            
            current_positions = lead_data.get('currentPositions', [])
            person_pos = current_positions[0].get('title', '') if current_positions else lead_data.get('headline', '')
            comp_name = current_positions[0].get('companyName', '') if current_positions else ''
            
            company_obj = lead_data.get('company', {})
            comp_desc = company_obj.get('description', '')
            comp_size = company_obj.get('staffCountRange', '') or company_obj.get('employeeCountRange', '')
            
            person_desc = lead_data.get('summary', '') or lead_data.get('headline', '')

            all_row_values.append([
                 fit_score, comp_name, comp_size, company_tagline, person_pos, 
                 first_name, last_name, email, phone, growth_angle, comp_desc, person_desc, profile_url
            ])
            
        body = {'values': all_row_values}
        
        try:
            self.sheet.values().append(
                spreadsheetId=self.sheet_id, range=range_name,
                valueInputOption="USER_ENTERED", body=body).execute()
                
            # Auto-resize columns to fit new data
            sheet_metadata = self.sheet.get(spreadsheetId=self.sheet_id).execute()
            # Need to get dynamic sheet title
            # Range name is "'Title'!A:L", extract Title
            title_str = range_name.split('!')[0].strip("'")
            sheet1_id = next((s['properties']['sheetId'] for s in sheet_metadata['sheets'] if s['properties']['title'] == title_str), None)
            
            if sheet1_id is not None:
                self.sheet.batchUpdate(spreadsheetId=self.sheet_id, body={
                    "requests": [{"autoResizeDimensions": {"dimensions": {"sheetId": sheet1_id, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 13}}}]
                }).execute()
        except Exception as e:
            print(f"Failed to append batch rows: {e}")

    def append_maps_batch(self, places_data: List[Dict[str, Any]], range_name: str = "MapsLeads!A:G"):
        """
        Appends multiple Maps leads to a dedicated Sheet tab in a single network call.
        Expected order: Business Name, Address, Phone, Website, Rating, Total Reviews, Type
        """
        if not places_data: return
        
        all_row_values = []
        
        for place in places_data:
            name = place.get('displayName', {}).get('text', '')
            address = place.get('formattedAddress', '')
            phone = place.get('nationalPhoneNumber', '')
            website = place.get('websiteUri', '')
            rating = place.get('rating', '')
            reviews = place.get('userRatingCount', '')
            b_type = place.get('primaryTypeDisplayName', {}).get('text', '')

            all_row_values.append([
                 name, address, phone, website, rating, reviews, b_type
            ])
            
        body = {'values': all_row_values}
        
        try:
            self.sheet.values().append(
                spreadsheetId=self.sheet_id, range=range_name,
                valueInputOption="USER_ENTERED", body=body).execute()
                
            # Auto-resize columns to fit new data
            sheet_metadata = self.sheet.get(spreadsheetId=self.sheet_id).execute()
            maps_sheet_id = next((s['properties']['sheetId'] for s in sheet_metadata['sheets'] if s['properties']['title'] == 'MapsLeads'), None)
            
            if maps_sheet_id is not None:
                self.sheet.batchUpdate(spreadsheetId=self.sheet_id, body={
                    "requests": [{"autoResizeDimensions": {"dimensions": {"sheetId": maps_sheet_id, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 7}}}]
                }).execute()
                
        except Exception as e:
            print(f"Failed to append batch rows to Maps: {e}")

import os
import base64
from email.message import EmailMessage
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/gmail.compose']

class GmailDispatcher:
    def __init__(self):
        self.creds = None
        self.service = None
        self._authenticate()

    def _authenticate(self):
        """
        Handles Google OAuth 2.0 to authorize sending/drafting emails on behalf of the user.
        Requires a 'client_secret.json' file downloaded from Google Cloud Console.
        """
        if os.path.exists('token.json'):
            self.creds = Credentials.from_authorized_user_file('token.json', SCOPES)
            
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                if not os.path.exists('client_secret.json'):
                    print("⚠️ client_secret.json missing. Cannot authenticate Gmail.")
                    return
                    
                # We use a local server flow that opens the browser for the user to log in
                flow = InstalledAppFlow.from_client_secrets_file('client_secret.json', SCOPES)
                self.creds = flow.run_local_server(port=0)
                
            with open('token.json', 'w') as token:
                token.write(self.creds.to_json())
                
        self.service = build('gmail', 'v1', credentials=self.creds)

    def create_draft(self, to_email: str, subject: str, body_text: str):
        """
        Creates a MIME email and saves it directly to the user's Gmail 'Drafts' folder.
        """
        if not self.service:
            print("⚠️ Gmail service not initialized. Skipping draft creation.")
            return None

        # Create the MIME message
        message = EmailMessage()
        message.set_content(body_text)
        message['To'] = to_email
        message['Subject'] = subject

        # Encode the message as required by the Gmail API
        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        create_message = {'message': {'raw': encoded_message}}

        try:
            draft = self.service.users().drafts().create(userId="me", body=create_message).execute()
            print(f"✅ Saved Draft to Gmail: '{subject}' (ID: {draft['id']})")
            return draft
        except Exception as e:
            print(f"❌ Error creating Gmail draft: {e}")
            return None

    def send_email_directly(self, to_email: str, subject: str, body_text: str):
        """
        Creates a MIME email and INSTANTLY SENDs it via the user's Gmail.
        """
        if not self.service:
            print("⚠️ Gmail service not initialized. Skipping email send.")
            return None

        # Create the MIME message
        message = EmailMessage()
        message.set_content(body_text)
        message['To'] = to_email
        message['Subject'] = subject

        # Encode the message as required by the Gmail API
        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        send_message = {'raw': encoded_message}

        try:
            sent = self.service.users().messages().send(userId="me", body=send_message).execute()
            print(f"🚀 Sent Email via Gmail: '{subject}' (ID: {sent['id']})")
            return sent
        except Exception as e:
            print(f"❌ Error sending Gmail email: {e}")
            return None

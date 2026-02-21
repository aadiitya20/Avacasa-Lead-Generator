import os
import requests

class SlackNotifier:
    def __init__(self, webhook_url: str = None):
        self.webhook_url = webhook_url or os.getenv("SLACK_WEBHOOK_URL")

    def notify_success(self, leads_added: int, sheet_url: str = "https://docs.google.com/spreadsheets/d/1pl9j6zN8tVziWEhc3vN2nKY1mI3AsKJ7EwULtw-Ip3s/edit"):
        """
        Sends a Slack notification upon successful completion of a scraping batch.
        """
        if not self.webhook_url:
            print("No SLACK_WEBHOOK_URL provided. Skipping Slack notification.")
            return

        message = {
            "text": f"✅ *Scraping & AI Personalization Complete!*\n\n{leads_added} new SaaS Leads have been appended to your Google Sheet with customized Icebreakers.\n\n<{sheet_url}|View Leads in Sheet>"
        }

        try:
            response = requests.post(self.webhook_url, json=message)
            response.raise_for_status()
            print("Slack notification sent successfully.")
        except requests.exceptions.RequestException as e:
            print(f"Failed to send Slack notification: {e}")

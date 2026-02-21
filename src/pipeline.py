import os
import streamlit as st
from dotenv import load_dotenv
import urllib.parse

# Load environment variables
load_dotenv()

from src.ai_agent import AIAgent
from src.search_aggregator import SearchAggregator
from src.sheets_manager import SheetsManager
from src.notifications import SlackNotifier
try:
    from src.email_dispatcher import GmailDispatcher
except ImportError:
    GmailDispatcher = None
from src.enrichment import DataEnricher

class LeadGenPipeline:
    def __init__(self, api_key: str = None):
        self.ai_agent = AIAgent(api_key=api_key)
        self.search = SearchAggregator(ai_agent=self.ai_agent) # Kept ai_agent for SearchAggregator as it was in original
        self.google_sheets = SheetsManager()
        self.notifier = SlackNotifier()
        self.gmail = GmailDispatcher() if GmailDispatcher else None
        self.enricher = DataEnricher()

    def run(self, form_data: dict, progress_callback=None):
        """
        Executes the full lead generation and personalization pipeline using Form Data.
        """
        def log(msg, step=None, pct=None):
            if progress_callback:
                 progress_callback(msg, step, pct)
            print(msg)

        logs = []
        leads_processed = 0

        try:
            # 1. AI Payload Generation
            log("🤖 Analyzing intent and formulating search query...", step="analyze")
            
            # Extract target volume from form, default to 100
            target_amount = form_data.get('volume', 100)
            
            payload = self.ai_agent.parse_user_intent(form_data)
            payload['maxResults'] = target_amount
            
            log(f"✅ Extracted Payload: {payload}", step="analyze_done")
            
            # 2. X-Ray Search Aggregation
            log(f"🔎 Running Multi-Query X-Ray Aggregator to find {payload.get('maxResults')} leads...", step="scrape")
            raw_profiles = self.search.aggregate_profiles(payload, progress_callback=log) # Changed self.scraper to self.search
            log(f"✅ Search Engine returned {len(raw_profiles)} valid profiles.", step="scrape_done")
            
            if not raw_profiles:
                log("⚠️ No profiles found. Exiting.", step="error")
                return leads_processed

            # 3. Dynamic Sheet Creation
            log("📁 Generating a suitable name for your new Google Sheet tab...", step="lookup")
            synthetic_req = f"{form_data.get('industry')} {form_data.get('titles')} {form_data.get('location')}"
            sheet_title = self.ai_agent.generate_sheet_name(synthetic_req)
            
            log(f"📝 Creating sheet tab '{sheet_title}'...", step="process")
            final_sheet_title = self.google_sheets.create_linkedin_sheet(sheet_title) # Changed self.sheets to self.google_sheets
            sheet_range = f"'{final_sheet_title}'!A:N" # Define sheet_range for individual appends

            # 4. Filter and Save (With Batching/Automation logic)
            log("⚙️ Processing profiles (Scoring, Drafting, Dispatching)...", step="process")
            
            auto_mode = form_data.get('auto_send', False)
            auto_limit = form_data.get('auto_limit', 15)
            auto_interval = form_data.get('auto_interval_hours', 3.0)
            
            valid_leads = []
            leads_added = 0
            
            # Batching Logic
            current_batch_count = 0
            
            import time
            seen_urls = set()
            total_profiles = len(raw_profiles)
            
            for i, profile in enumerate(raw_profiles):
                current_pct = 40 + int((i / total_profiles) * 50) # Processing takes up 40% to 90% of the bar
                
                # Check if we hit the automation loop limit
                if auto_mode and current_batch_count >= auto_limit:
                     log(f"🕒 Auto-Pilot Limit Reached ({auto_limit} emails). Sleeping for {auto_interval} hours to prevent spam filters...", step="info")
                     time.sleep(auto_interval * 3600)
                     current_batch_count = 0 # Reset batch counter after sleep
                profile_url = profile.get("url") or profile.get("linkedinUrl")
                if not profile_url or profile_url in seen_urls:
                    continue
                    
                seen_urls.add(profile_url)
                
                name = f"{profile.get('firstName', '')} {profile.get('lastName', '')}"
                position = profile.get('headline', '')
                
                current_positions = profile.get('currentPositions', [])
                company = current_positions[0].get('companyName', '') if current_positions else ''
                
                summary = profile.get('summary', '')
                
                log(f"🧠 Scoring lead: {name}...", step="info")
                score = self.ai_agent.score_lead(name, position, company, summary)
                profile['fit_score'] = score
                
                # Skip low-quality leads
                if score < 6:
                     log(f"⏭️ Skipping {name} (Low ICP Fit Score: {score}/10)", step="info")
                     continue
                     
                log(f"🏢 Generating tagline for company: {company}...", step="info")
                company_obj = profile.get('company', {})
                comp_desc = company_obj.get('description', '') if isinstance(company_obj, dict) else ''
                
                tagline = self.ai_agent.generate_company_intelligence(comp_desc)
                profile['company_tagline'] = tagline
                
                log(f"📈 Generating Case Study Hook for {name}...", step="info")
                growth_angle = self.ai_agent.generate_growth_angle(
                    name=name,
                    company=company,
                    headline=position,
                    summary=summary,
                    form_data=form_data
                )
                profile['growth_angle'] = growth_angle
                
                # Check for existing contact info
                existing_email = profile.get('emails', [])
                existing_phone = profile.get('phoneNumbers', [])
                
                # Enrich missing contact info
                if not existing_email or not existing_phone:
                    log(f"🔎 Web-Sleuthing for missing contact info for {name} ({company})...", step="info")
                    try:
                        enriched_data = self.enricher.enrich_lead(name, company, profile.get('companyWebsite', ''))
                        
                        if not existing_email and enriched_data.get("email"):
                            profile['emails'] = [{'email': enriched_data['email']}]
                            log(f"✉️ Found Email: {enriched_data['email']}", step="info")
                            
                        if not existing_phone and enriched_data.get("phone"):
                            profile['phoneNumbers'] = [{'number': enriched_data['phone']}]
                            log(f"📞 Found Phone: {enriched_data['phone']}", step="info")
                    except Exception as enrich_e:
                        log(f"⚠️ Search failed for {name}: {enrich_e}", step="info")

                # 5. Generate Personalized Email
                log(f"✍️ Drafting personalized email for {name}...", step="info")
                email_draft = self.ai_agent.draft_cold_email(
                    name=name,
                    company=company,
                    headline=position,
                    summary=summary,
                    growth_angle=growth_angle,
                    form_data=form_data
                )
                subject = email_draft.get('subject', f"Quick question about {company}")
                body = email_draft.get('body', "")
                profile['email_subject'] = subject
                profile['email_body'] = body
                profile['drafted_email'] = f"Subject: {subject}\n\n{body}"

                email = profile.get('emails')[0].get('email') if profile.get('emails') else None
                
                # --- 7. Gmail Dispatching Logic ---
                if self.gmail and email: # Only try to email if we actually found an email address
                    if auto_mode:
                        log(f"🚀 AUTO-SENDING email directly to {email}...", step="info", pct=current_pct)
                        try:
                             self.gmail.send_email_directly(to_email=email, subject=subject, body_text=body)
                             current_batch_count += 1
                        except Exception as e:
                             log(f"❌ Failed to send email to {email}: {e}", step="info", pct=current_pct)
                    else:
                        log(f"📝 Saving email to Gmail Drafts for {email}...", step="info", pct=current_pct)
                        self.gmail.create_draft(to_email=email, subject=subject, body_text=body)
                elif not email:
                    log(f"⚠️ No email found. Skipping Gmail dispatch for {name}.", step="info", pct=current_pct)
                elif not self.gmail:
                    log(f"ℹ️ Gmail not connected. Storing lead {name} without drafting email.", step="info", pct=current_pct)
                
                # Add to valid leads
                valid_leads.append(profile)
                
            if valid_leads:
                log(f"💾 Batch saving {len(valid_leads)} valid leads to tab '{final_sheet_title}'...", step="info")
                self.google_sheets.append_leads_batch(valid_leads, range_name=f"'{final_sheet_title}'!A:N")
                leads_processed = len(valid_leads)
                
            log(f"✅ Processing complete! Added {leads_processed} new leads to sheet '{final_sheet_title}'.", step="process_done")
            
            # 5. Notify Slack
            if leads_processed > 0:
                 log("🔔 Sending Slack notification...", step="notify")
                 self.notifier.notify_success(leads_processed)
            
            return leads_processed, valid_leads

        except Exception as e:
            log(f"❌ Error in pipeline: {str(e)}", step="error")
            raise e

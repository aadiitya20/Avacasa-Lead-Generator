import os
import json
from pydantic import BaseModel, Field
from typing import List, Dict
from pydantic import BaseModel, Field
from typing import List
from google import genai
from src.prompts import (
    INTENT_PARSING_PROMPT,
    SHEET_TITLE_TEMPLATE,
    LEAD_SCORING_TEMPLATE,
    COMPANY_INTELLIGENCE_TEMPLATE
)

class SearchAggregatorPayload(BaseModel):
    queries: List[str] = Field(description="A list of distinct Google X-Ray search query variations targeting LinkedIn profiles (e.g., 'site:linkedin.com/in \"SaaS\" \"Founder\" \"London\"'). Generate at least 5-10 variations using different synonyms for titles, industries, and locations to ensure maximum unique results.")
    maxResults: int = Field(description="Exact total number of leads desired by the user. If not specified, default to 100.", default=100)

class SnippetProfile(BaseModel):
    firstName: str = Field(description="First name extracted from snippet", default="")
    lastName: str = Field(description="Last name extracted from snippet", default="")
    headline: str = Field(description="Current job title or headline extracted from snippet", default="")
    companyName: str = Field(description="Current company name extracted from snippet", default="")
    summary: str = Field(description="Any extra summary details", default="")

class AIAgent:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is missing from environment variables.")
            
        self.client = genai.Client(api_key=self.api_key)
        self.model_name = "gemini-2.5-flash"

    def parse_user_intent(self, form_data: Dict) -> dict:
        """
        Translates specific form inputs into a robust set of Google X-Ray search queries.
        """
        synthetic_request = (
            f"Volume: {form_data.get('volume', 100)}\n"
            f"Industry: {form_data.get('industry')}\n"
            f"Location: {form_data.get('location')}\n"
            f"Titles: {form_data.get('titles')}\n"
            f"Company Size: {form_data.get('company_size')}\n"
            f"Seniority: {form_data.get('seniority')}\n"
            f"Include Keywords (Must Have): {form_data.get('include_keywords')}\n"
            f"Exclude Keywords (Must NOT Have): {form_data.get('exclude_keywords')}"
        )
        prompt = INTENT_PARSING_PROMPT.format(user_request=synthetic_request)
        
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    'response_mime_type': 'application/json',
                    'response_schema': SearchAggregatorPayload.model_json_schema(),
                    'temperature': 0.7
                }
            )
            data = json.loads(response.text)
            # Ensure it actually has the 'queries' key, otherwise wrap it safely
            if "queries" not in data:
                 if "searchQueries" in data:
                      data["queries"] = data["searchQueries"]
                 else:
                      data["queries"] = [f"site:linkedin.com/in \"{form_data.get('titles', '')}\" \"{form_data.get('industry', '')}\""]
            return data
        except Exception as e:
            print(f"Failed to parse AI intent JSON: {e}")
            # Safe Fallback to prevent pipeline crash
            return {
                "queries": [
                    f"site:linkedin.com/in \"{form_data.get('titles', 'Manager')}\" \"{form_data.get('industry', 'Business')}\" \"{form_data.get('location', '')}\""
                ],
                "maxResults": form_data.get('volume', 100)
            }

    def parse_search_snippet(self, title: str, snippet: str) -> dict:
        """
        Extracts structured LinkedIn profile info from a raw Google Search text snippet.
        """
        prompt = f"""Extract the person's professional details from this search result.
Title: {title}
Snippet: {snippet}

If you cannot confidently extract a name and company, leave them completely blank."""
        
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    'response_mime_type': 'application/json',
                    'response_schema': SnippetProfile.model_json_schema(),
                    'temperature': 0.1
                }
            )
            return json.loads(response.text)
        except Exception as e:
            return {}

    def generate_sheet_name(self, user_request: str) -> str:
        """
        Generates a short, suitable name for a Google Sheet tab based on the user's prompt.
        """
        prompt = SHEET_TITLE_TEMPLATE.format(user_request=user_request)
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config={'temperature': 0.3}
        )
        return response.text.strip()[:30].replace("[", "").replace("]", "").replace("*", "").replace("?", "").replace(":", "").replace("/", "")

    def score_lead(self, name: str, position: str, company: str, summary: str) -> int:
        """
        Evaluates a lead from 0 to 10 based on ICP fit.
        """
        prompt = LEAD_SCORING_TEMPLATE.format(
            name=name, position=position, company_name=company, summary=summary
        )
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config={'temperature': 0.1}
        )
        try:
            score_text = response.text.strip()
            # Try to grab the first number found
            import re
            numbers = re.findall(r'\d+', score_text)
            return int(numbers[0]) if numbers else 5
        except Exception:
            return 5 # Default middle score if parsing fails
            
    def generate_company_intelligence(self, description: str) -> str:
        """
        Generates a punchy 1-sentence tagline of what the company does.
        """
        if not description or len(description.strip()) < 10:
            return "Unknown"
            
        prompt = COMPANY_INTELLIGENCE_TEMPLATE.format(description=description)
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config={'temperature': 0.2}
        )
        return response.text.strip().replace("\n", " ").strip('"').strip("'")
        
    def generate_growth_angle(self, name: str, company: str, headline: str, summary: str, form_data: Dict) -> str:
        """
        Generates a highly personalized 'Case Study / Growth Hook' for a specific lead.
        """
        from src.prompts import GROWTH_ANGLE_TEMPLATE
        prompt = GROWTH_ANGLE_TEMPLATE.format(
            name=name,
            company=company,
            headline=headline,
            summary=summary,
            industry=form_data.get('industry', 'B2B'),
            target_audience=form_data.get('titles', 'decision makers')
        )
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={'temperature': 0.7}
            )
            return response.text.strip().replace("\n", " ")
        except:
            return ""

    def draft_cold_email(self, name: str, company: str, headline: str, summary: str, growth_angle: str, form_data: Dict) -> dict:
        """
        Generates a full, personalized cold email (Subject + Body) using the generated hook and the user's uploaded pitch deck.
        Returns a dictionary containing 'subject' and 'body'.
        """
        from src.prompts import COLD_EMAIL_DRAFT_TEMPLATE
        
        user_pitch = form_data.get('user_pitch_text', '')
        if not user_pitch or user_pitch.strip() == "PITCH DECK DOC:\n\n\nUSER SCRIPT/NOTES:":
            # If no pitch is provided, fall back to a generic default so it doesn't break
            user_pitch = "We build custom, autonomous AI Lead Generation Systems that completely replace Apify, Apollo, and expensive SDR agencies."

        prompt = COLD_EMAIL_DRAFT_TEMPLATE.format(
            name=name,
            company=company,
            headline=headline,
            summary=summary,
            industry=form_data.get('industry', 'B2B'),
            growth_angle=growth_angle,
            user_pitch_text=user_pitch
        )
        
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={'temperature': 0.8}
            )
            raw_text = response.text.strip().replace("\n", " ")
            # Attempt basic JSON cleanup
            if "{" in raw_text and "}" in raw_text:
                 import json
                 start = raw_text.find("{")
                 end = raw_text.rfind("}") + 1
                 json_str = raw_text[start:end]
                 return json.loads(json_str)
            else:
                 return {"subject": f"Quick thought on {company}", "body": raw_text}
        except Exception as e:
            return {"subject": "Automated Outreach", "body": f"Error drafting email: {str(e)}"}

INTENT_PARSING_PROMPT = """You are an expert LinkedIn OSINT (Open Source Intelligence) researcher.
Your job is to read a user's lead generation request and build a highly robust, multi-query Google X-Ray Search matrix targeting LinkedIn profiles.

CRITICAL RULES:
1. Since Google limits results per query, you MUST generate at least 5-10 distinct, highly varied search queries to hit the requested volume.
2. Vary the job titles (e.g. "CEO" vs "Founder" vs "Chief Executive").
3. Vary the location descriptors (e.g. "New York" vs "Greater New York City Area").
4. If "Include Keywords", "Tech Stack", or "Funding Stage" are provided, you MUST append them to EVERY query using strict boolean math: e.g. `+"React"` or `+"Series A"`.
5. If "Exclude Keywords" or "Negative Personas" are provided, you MUST explicitly exclude them from EVERY query: e.g. `-"Consultant"`.

User Request Details:
{user_request}

Return ONLY a raw JSON object with this exact structure (no markdown, no backticks):
{{
    "queries": ["site:linkedin.com/in \\"Title\\" \\"Location\\" +\\"MustHave\\" -\\"Avoid\\"", ...],
    "maxResults": 100
}}
"""

SHEET_TITLE_TEMPLATE = """You are an expert at summarizing intents into brief folder names.
Generate a short title (2-4 words) for a Google Sheet tab based on this user request.
Do not use any special characters. Return ONLY the title text. Example: "SaaS Founders London"

User Request: {user_request}
Title:"""


LEAD_SCORING_TEMPLATE = """You are an expert Sales Development Representative Manager.
Your job is to read a LinkedIn profile's data and score them on a scale of 0 to 10 based on how likely they are to be a good target for B2B SaaS outreach.

A perfect "10" is a Founder, CEO, or high-level decision maker at a small-to-medium sized SaaS or Tech company.
A "0" is someone in a completely unrelated industry (e.g., a cashier, a student, or a retired person).

Review the following lead:
Name: {name}
Headline / Position: {position}
Company Name: {company_name}
Summary: {summary}

Output ONLY the integer score from 0 to 10. Do not include any explanation.
Score:"""

COMPANY_INTELLIGENCE_TEMPLATE = """You are an expert SDR Intelligence Researcher.
Your job is to read a company's description and generate a SINGLE, punchy, 1-sentence tagline of exactly what the company does, so an SDR can easily understand it at a glance.

If the description is empty or too vague, return 'Unknown'.
Never use filler words like "This company is...". Start directly with the action or product (e.g., "B2B SaaS platform for automating HR tasks.").

Company Description: {description}
Tagline:"""

GROWTH_ANGLE_TEMPLATE = """You are an elite B2B SDR writing a personalized cold-email hook.
Your goal is to generate a single, highly engaging sentence that suggests a "Growth Angle" or "Case Study" relevant to this specific lead.
It should sound like it was written by a human. Do NOT be overly formal or robotic. 
Use their first name if possible. Reference their industry or company.

Lead Name: {name}
Company: {company}
Title: {headline}
Summary: {summary}
Our Target Industry: {industry}
Our Target Audience: {target_audience}

Example Output: "Hey John, since Acme Corp is scaling rapidly in the FinTech space, a case study on how we reduced payment latency for similar startups might be highly relevant to your team."
Example Output: "Sarah, noticed you're leading operations at TechFlow - we just published a growth framework specifically on how B2B SaaS companies are automating their onboarding that I thought you'd find interesting."

Write the 1-sentence growth angle hook now:"""

COLD_EMAIL_DRAFT_TEMPLATE = """You are an elite B2B SDR writing a highly personalized cold email.
Your goal is to weave the Lead's personal background with the User's Product Pitch to create an incredibly relevant, compelling, and human-sounding outbound email.

CRITICAL RULES:
1. Keep it concise. No fluff. Maximum 4-5 sentences.
2. The tone must be conversational, confident, and professional (not robotic).
3. Do not use placeholder brackets like [Your Name]. Just write the body of the email.
4. If the User's Pitch is empty, just write a generic but good cold email checking if they need help with lead generation.

--- LEAD BACKGROUND ---
Name: {name}
Title: {headline}
Company: {company}
Industry: {industry}
Summary: {summary}
Growth Angle Hook: {growth_angle}

--- OUR PRODUCT / PITCH ---
{user_pitch_text}

Write the final Cold Email draft now:"""

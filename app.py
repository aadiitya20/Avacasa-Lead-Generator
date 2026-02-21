import streamlit as st
import time
import os
import csv
import io
import json
import PyPDF2
from dotenv import load_dotenv

# Force reload of .env to clear old keys from os.environ
load_dotenv(override=True)

from src.pipeline import LeadGenPipeline
from src.maps_pipeline import MapsPipeline

PRESETS_FILE = "audiences.json"
STATS_FILE = "stats.json"

def load_presets():
    if not os.path.exists(PRESETS_FILE): return {}
    try:
        with open(PRESETS_FILE, 'r') as f: return json.load(f)
    except: return {}

def save_presets(presets):
    with open(PRESETS_FILE, 'w') as f: json.dump(presets, f, indent=4)
    
def load_stats():
    if not os.path.exists(STATS_FILE): return {"total_leads": 0, "total_emails": 0}
    try:
        with open(STATS_FILE, 'r') as f: return json.load(f)
    except: return {"total_leads": 0, "total_emails": 0}

def update_stats(new_leads, new_emails):
    stats = load_stats()
    stats["total_leads"] += new_leads
    stats["total_emails"] += new_emails
    with open(STATS_FILE, 'w') as f: json.dump(stats, f, indent=4)

st.set_page_config(
    page_title="Avacasa Lead Engine",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Premium B2B SaaS Dashboard Inspired)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* 1. Global Background & Typography */
    .stApp {
        background-color: #22232a !important; /* Main Dashboard Slate Canvas */
        color: #d1d5db; /* Soft Off-White Text */
        font-family: 'Inter', sans-serif;
    }
    
    /* Hide the default Streamlit top header line */
    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    /* 2. Bold, Clean SaaS Headers */
    h1, h2, h3, h4, h5 {
        color: #ffffff !important;
        font-weight: 600 !important;
        letter-spacing: -0.5px;
    }
    
    /* Specifically style the page title */
    .gradient-text {
        color: #ffffff !important; /* Solid White instead of gradient for a cleaner SaaS look */
        font-size: 2.5rem;
        font-weight: 700;
        letter-spacing: -1px;
        margin-bottom: 0px;
        padding-bottom: 0px;
    }

    /* 3. The Sidebar / Navigation Panel */
    section[data-testid="stSidebar"] {
        background-color: #1e1e24 !important; /* Slightly darker than main canvas */
        border-right: 1px solid #2a2b36;
    }
    
    /* Style the Navigation Radio Buttons to look like Sidebar Menu Items */
    div.row-widget.stRadio > div {
        display: flex;
        flex-direction: column;
        gap: 8px;
    }
    div.row-widget.stRadio > div > label {
        background-color: transparent;
        padding: 12px 16px;
        border-radius: 8px;
        cursor: pointer;
        transition: all 0.2s ease;
        margin-bottom: 4px;
    }
    div.row-widget.stRadio > div > label:hover {
        background-color: #2a2b36;
    }
    /* Highlight the "Active" sidebar item */
    div.row-widget.stRadio > div > label[data-baseweb="radio"] > div:first-child[data-checked="true"] {
         display: none; /* Hide the actual radio circle */
    }
    div.row-widget.stRadio > div > label[data-baseweb="radio"] > div:first-child {
         display: none; /* Hide all radio circles */
    }
    div.row-widget.stRadio > div > label:has(div[data-checked="true"]) {
         background-color: rgba(0, 195, 137, 0.1);
         color: #00C389 !important;
         border-left: 3px solid #00C389;
         font-weight: 600;
    }

    /* 4. Dashboard Widgets & Cards */
    div[data-testid="stForm"], .stStatus, div[data-testid="stMetric"], div[data-testid="stExpander"] {
        background-color: #2a2b36 !important; /* Elevated Card Color */
        border: 1px solid #363745 !important;
        border-radius: 16px !important;
        padding: 24px !important;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1) !important;
    }
    
    /* Remove padding inside expanders so they match cards */
    div[data-testid="stExpander"] { padding: 0px !important; }
    div[data-testid="stExpander"] > summary { padding: 16px 24px !important; }
    div[data-testid="stExpanderDetails"] { padding: 0px 24px 24px 24px !important; }

    /* Fix Metric text */
    div[data-testid="stMetricValue"] > div {
        color: #ffffff;
        font-weight: 700;
        font-size: 2.5rem;
    }
    div[data-testid="stMetricLabel"] > div > div > p {
        color: #8b949e !important;
        font-size: 1rem;
    }

    /* 5. Modern Premium Inputs */
    .stTextInput>div>div>input, .stNumberInput>div>div>input, .stMultiSelect>div>div>div, .stSelectbox>div>div>div, .stTextArea>div>div>textarea {
        background-color: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid #363745 !important;
        color: #ffffff !important;
        border-radius: 8px !important;
        padding: 12px 16px !important;
        font-size: 0.95rem !important;
        transition: all 0.2s ease;
    }
    /* Input Hover/Focus state */
    .stTextInput>div>div>input:focus, .stNumberInput>div>div>input:focus, .stMultiSelect>div>div>div:focus-within, .stSelectbox>div>div>div:focus-within, .stTextArea>div>div>textarea:focus {
        border-color: #00C389 !important;
        background-color: rgba(255, 255, 255, 0.06) !important;
        box-shadow: 0 0 0 1px #00C389 !important;
    }
    
    /* Hide number input up/down arrows for cleaner look */
    input[type=number]::-webkit-inner-spin-button, 
    input[type=number]::-webkit-outer-spin-button { 
      -webkit-appearance: none; 
      margin: 0; 
    }

    /* 6. Primary SaaS Button (Mint Green Matte) */
    .stButton>button {
        background-color: #00C389 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important; /* Less rounded pill, more professional SaaS button */
        padding: 0.75rem 1.5rem !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        letter-spacing: 0.5px;
        transition: all 0.2s ease !important;
        width: 100%;
    }
    .stButton>button:hover {
        background-color: #00A674 !important; /* Slightly darker mint on hover */
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0, 195, 137, 0.3) !important;
    }
    
    /* Small exception for the Launch button to make it pop */
    button[kind="primaryFormSubmit"] {
        height: 54px !important;
        font-size: 1.1rem !important;
    }
</style>
""", unsafe_allow_html=True)

# --- Session State Initialization ---
if "audience" not in st.session_state:
    st.session_state["audience"] = {
        "industry": "", "titles": "", "location": "", "company_size": "", 
        "volume": 100, "seniority": [], "include_keywords": "", "exclude_keywords": "",
        "funding_stage": "", "tech_stack": "", "negative_personas": ""
    }
if "knowledge" not in st.session_state:
    st.session_state["knowledge"] = {
        "pitch_text": "", "sample_script": ""
    }
if "latest_leads" not in st.session_state:
    st.session_state["latest_leads"] = []

# --- Sidebar Navigation ---
with st.sidebar:
    st.markdown("## ⚡ Avacasa Engine")
    st.markdown("---")
    page = st.radio("Navigation", [
        "🏠 Dashboard", 
        "🎯 Audience Builder", 
        "🧠 Knowledge Base", 
        "🚀 Campaign Launcher", 
        "📨 Review & Send",
        "🗺️ Local Businesses"
    ])
    st.markdown("---")
    with st.expander("🛠️ System Status", expanded=True):
        st.write(f"GEMINI: {'✅' if os.getenv('GEMINI_API_KEY') else '❌'}")
        st.write(f"APIFY: {'✅' if os.getenv('APIFY_API_KEY') else '❌'}")
        st.write(f"MAPS: {'✅' if os.getenv('GOOGLE_MAPS_API_KEY') else '❌'}")
        st.write(f"GMAIL: {'✅' if os.path.exists('credentials.json') else '❌'}")

# --- Page Actions ---
st.markdown(f'<h1 class="gradient-text">{page.split(" ", 1)[1]}</h1>', unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

if page == "🏠 Dashboard":
    st.markdown("<p style='font-size: 1.2rem; color: #8b949e; margin-bottom: 2rem;'>Intelligent B2B Lead Generation & Personalization at Scale.</p>", unsafe_allow_html=True)
    st.markdown("Use the sidebar to organically build your audience, inject your pitch deck, and launch outbound campaigns.")
    st.markdown("---")
    
    stats = load_stats()
    sess_drafts = sum(1 for l in st.session_state["latest_leads"] if "drafted_email" in l)
    
    st.markdown("### 📊 Real-Time Analytics")
    colA, colB, colC = st.columns(3)
    with colA:
        st.metric(label="Total Leads Generated (All-Time)", value=stats["total_leads"], delta=f"+{len(st.session_state['latest_leads'])} this session")
    with colB:
        st.metric(label="Emails Drafted/Sent (All-Time)", value=stats["total_emails"], delta=f"+{sess_drafts} this session")
    with colC:
        st.metric(label="System Status", value="Online 🟢")
elif page == "🎯 Audience Builder":
    st.markdown("### 📂 Saved Audience Presets")
    presets = load_presets()
    col_p1, col_p2, col_p3 = st.columns([2, 1, 1])
    with col_p1:
        selected_preset = st.selectbox("Select Preset", ["-- Create New --"] + list(presets.keys()), label_visibility="collapsed")
    with col_p2:
        if st.button("Load Preset"):
            if selected_preset != "-- Create New --" and selected_preset in presets:
                # Merge into current session state safely
                for k, v in presets[selected_preset].items():
                    st.session_state["audience"][k] = v
                st.rerun()
    with col_p3:
        if st.button("Delete Preset"):
            if selected_preset != "-- Create New --" and selected_preset in presets:
                del presets[selected_preset]
                save_presets(presets)
                # wipe state
                st.session_state["audience"] = {k: "" if isinstance(v, str) else ([] if isinstance(v, list) else (100 if k == 'volume' else v)) for k, v in st.session_state["audience"].items()}
                st.rerun()

    st.markdown("---")
    st.markdown("### ⚙️ Persona Configuration")
    with st.form("audience_form"):
        col1, col2 = st.columns(2)
        with col1:
            industry = st.text_input("🏢 Target Industry", value=st.session_state["audience"]["industry"], placeholder="e.g. B2B SaaS")
            titles = st.text_input("👔 Target Job Titles", value=st.session_state["audience"]["titles"], placeholder="e.g. Founder, CEO")
            location = st.text_input("📍 Geographic Location", value=st.session_state["audience"]["location"], placeholder="e.g. New York City")
        with col2:
            company_size = st.text_input("📈 Target Company Size", value=st.session_state["audience"]["company_size"], placeholder="e.g. 50-200 employees")
            volume = st.number_input("🎯 Lead Volume Target", min_value=1, max_value=500, value=st.session_state["audience"]["volume"])
            seniority = st.multiselect("⭐ Seniority Level", ["Owner / Partner", "C-Level (CEO, CTO)", "VP Level", "Director", "Manager", "Entry Level"], default=st.session_state["audience"]["seniority"])
            
        st.markdown("---")
        st.markdown("### 🔧 Advanced Enterprise Filters")
        colA, colB, colC = st.columns(3)
        with colA:
            funding_stage = st.text_input("💰 Funding Stage", value=st.session_state["audience"].get("funding_stage", ""), placeholder="e.g. Series A, Bootstrapped")
        with colB:
            tech_stack = st.text_input("⚙️ Required Tech Stack", value=st.session_state["audience"].get("tech_stack", ""), placeholder="e.g. React, Salesforce")
        with colC:
            negative_personas = st.text_input("🚫 Negative Personas", value=st.session_state["audience"].get("negative_personas", ""), placeholder="e.g. Consultants, Agencies")

        st.markdown("---")
        st.markdown("### 🔍 Strict Booleans")
        col3, col4 = st.columns(2)
        with col3:
             include_keywords = st.text_input("➕ Include Keywords", value=st.session_state["audience"]["include_keywords"], placeholder="Must be on their profile")
        with col4:
             exclude_keywords = st.text_input("➖ Exclude Keywords", value=st.session_state["audience"]["exclude_keywords"], placeholder="Violently reject these words")
             
        st.markdown("<br>", unsafe_allow_html=True)
        preset_name_input = st.text_input("Preset Name (for saving)", placeholder="e.g. Tech Directors in NY")
        
        if st.form_submit_button("Save Audience Profile 💾"):
            new_aud = {
                "industry": industry, "titles": titles, "location": location,
                "company_size": company_size, "volume": volume, "seniority": seniority,
                "include_keywords": include_keywords, "exclude_keywords": exclude_keywords,
                "funding_stage": funding_stage, "tech_stack": tech_stack, "negative_personas": negative_personas
            }
            st.session_state["audience"] = new_aud
            
            if preset_name_input.strip():
                 presets[preset_name_input.strip()] = new_aud
                 save_presets(presets)
                 st.toast(f"✅ Preset '{preset_name_input}' Saved!")
            else:
                 st.toast("✅ Audience Profile Updated (Unsaved Preset)!")

elif page == "🧠 Knowledge Base":
    with st.form("knowledge_form"):
        st.markdown("<p style='color: #8b949e;'>Upload your Pitch Deck or script. The AI will read this to write completely personalized cold emails for every lead.</p>", unsafe_allow_html=True)
        col5, col6 = st.columns(2)
        with col5:
             uploaded_deck = st.file_uploader("📄 Upload Pitch Deck (PDF)", type=["pdf"])
        with col6:
             sample_script = st.text_area("✍️ Or paste a Sample Script / Value Prop", value=st.session_state["knowledge"]["sample_script"], height=200)
             
        if st.form_submit_button("Save Knowledge Base 💾"):
            pitch_text = ""
            if uploaded_deck is not None:
                try:
                    pdf_reader = PyPDF2.PdfReader(uploaded_deck)
                    for page_num in range(len(pdf_reader.pages)):
                        extracted = pdf_reader.pages[page_num].extract_text()
                        if extracted:
                            pitch_text += extracted + "\n"
                    st.toast("✅ PDF Parsed Successfully!")
                except Exception as e:
                    st.error(f"Could not read PDF: {e}")
            else:
                pitch_text = st.session_state["knowledge"]["pitch_text"]
                
            st.session_state["knowledge"]["pitch_text"] = pitch_text
            st.session_state["knowledge"]["sample_script"] = sample_script
            st.toast("✅ Knowledge Base Saved!")

elif page == "🚀 Campaign Launcher":
    aud = st.session_state["audience"]
    know = st.session_state["knowledge"]
    
    st.markdown("### Step 1: Review Modules")
    if not aud["industry"] or not aud["titles"] or not aud["location"]:
        st.warning("⚠️ Your Audience Profile is incomplete. Please visit the **🎯 Audience Builder** tab to configure who you want to target.")
    else:
        st.success(f"✅ Target Audience: {aud['volume']} highly-filtered leads in {aud['industry']} ({aud['location']})")
        
    if not know["pitch_text"] and not know["sample_script"]:
        st.info("ℹ️ No Knowledge Base provided. The AI will use a standard generic outreach template.")
    else:
        st.success(f"✅ Knowledge Base Loaded (Ready for hyper-personalization).")
        
    st.markdown("---")
    st.markdown("### Step 2: Email Automation Settings")
    
    with st.form("launch_form"):
        mode = st.radio("Select Operating Mode", ["📝 Safe Mode: Save AI Emails to Gmail Drafts Only", "🔥 Auto-Pilot: Send Emails Immediately (Background Loop)"])
        
        auto_interval = 0.0
        auto_limit = 0
        if "Auto-Pilot" in mode:
             st.error("🚨 SECURITY WARNING: You are about to enable Auto-Pilot. This will physically send emails from your connected Gmail account without human review. Ensure your limits are safe below to avoid spam filters.")
             col7, col8 = st.columns(2)
             with col7:
                  auto_limit = st.number_input("📤 Max Emails per Batch", min_value=1, max_value=50, value=15)
             with col8:
                  auto_interval = st.number_input("⏱️ Wait Between Batches (Hours)", min_value=0.1, max_value=24.0, value=3.0, step=0.1)
                  
             confirm = st.checkbox("I authorize this system to automatically send emails via my Gmail.", value=False)
        else:
             confirm = True
             
        st.markdown("<br>", unsafe_allow_html=True)
        submit_btn = st.form_submit_button("Launch Campaign 🚀")
        
        if submit_btn:
            gemini_key = os.getenv('GEMINI_API_KEY')
            if not gemini_key:
                st.error("Missing Gemini API Key in .env!")
            elif not aud["industry"] or not aud["titles"] or not aud["location"]:
                st.error("Cannot launch: Incomplete Audience Builder. Please fill out the Audience tab first.")
            elif "Auto-Pilot" in mode and not confirm:
                st.error("Security blocks active: You must check the confirmation box to launch in Auto-Pilot mode.")
            else:
                final_user_pitch = f"PITCH DECK DOC:\n{know['pitch_text']}\n\nUSER SCRIPT/NOTES:\n{know['sample_script']}"
                
                form_data = {
                    "industry": aud["industry"],
                    "titles": aud["titles"],
                    "location": aud["location"],
                    "company_size": aud["company_size"],
                    "volume": aud["volume"],
                    "seniority": ", ".join(aud["seniority"]) if aud["seniority"] else "",
                    "include_keywords": aud["include_keywords"],
                    "exclude_keywords": aud["exclude_keywords"],
                    "funding_stage": aud.get("funding_stage", ""),
                    "tech_stack": aud.get("tech_stack", ""),
                    "negative_personas": aud.get("negative_personas", ""),
                    "user_pitch_text": final_user_pitch,
                    "auto_send": "Auto-Pilot" in mode,
                    "auto_limit": auto_limit,
                    "auto_interval_hours": auto_interval
                }
                
                st.markdown("---")
                st.markdown("### ⚙️ Engine Execution Status")
                status_text = st.empty()
                progress_bar = st.progress(0)
                
                try:
                    pipeline = LeadGenPipeline(api_key=gemini_key)
                    def ui_callback(msg, step=None, pct=None):
                        # Filter out spammy logs from showing in the UI, but update the high-level text
                        if "⏭" in msg or "🕒" in msg or "✅" in msg or "❌" in msg or "⚠️" in msg or "ℹ️" in msg:
                             pass
                        else:
                             status_text.markdown(f"**Current Operation:** {msg}")
                             
                        if pct is not None:
                             progress_bar.progress(pct)
                        elif step == "analyze": progress_bar.progress(10)
                        elif step == "scrape": progress_bar.progress(30)
                        elif step == "lookup": progress_bar.progress(35)
                        elif step == "process": progress_bar.progress(40)
                        elif step == "process_done": progress_bar.progress(95)
                        elif step == "error": 
                             status_text.error("System Error")
                             progress_bar.progress(100)
                    
                    time_start = time.time()
                    leads_added, valid_leads = pipeline.run(form_data, progress_callback=ui_callback)
                    duration = round(time.time() - time_start, 1)
                    
                    progress_bar.progress(100)
                    status_text.success(f"Execution Complete! Generated **{leads_added}** highly-scored leads in **{duration}s**.")
                    st.toast("✅ Campaign Execution Finished!")
                    
                    if valid_leads:
                        st.session_state['latest_leads'] = valid_leads
                        output = io.StringIO()
                        keys = valid_leads[0].keys()
                        dict_writer = csv.DictWriter(output, fieldnames=keys, extrasaction='ignore')
                        dict_writer.writeheader()
                        dict_writer.writerows(valid_leads)
                        st.session_state['csv_data'] = output.getvalue().encode('utf-8')
                        
                        # Update Historical Dashboard Metrics
                        drafts_made = sum(1 for l in valid_leads if "drafted_email" in l)
                        update_stats(leads_added, drafts_made)
                        
                except Exception as e:
                    import traceback
                    st.error(f"Pipeline crashed abruptly: {str(e)}")
                    st.error(traceback.format_exc())
                    status_text.error("System Failure")
            
    # Rendering Download Button safely outside of the st.form
    if 'csv_data' in st.session_state and st.session_state['csv_data']:
         st.markdown("---")
         st.download_button("📥 Export CRM Data (CSV)", data=st.session_state['csv_data'], file_name='linkedin_leads.csv', mime='text/csv')

elif page == "📨 Review & Send":
    st.markdown("<p style='color: #8b949e;'>Review the AI-generated drafts from your latest run before physically dispatching them from your outbox.</p>", unsafe_allow_html=True)
    if not st.session_state['latest_leads']:
        st.info("Your Outbox is empty. Run a Campaign first to generate email drafts!")
    else:
        try:
             from src.email_dispatcher import GmailDispatcher
             gmail = GmailDispatcher()
             st.toast("✅ Connected to Google Mail API")
        except ImportError:
             gmail = None
             st.warning("Gmail Dispatcher not installed properly.")
        except Exception as e:
             gmail = None
             st.error(f"Gmail Authentication Failed: {e}")
             
        for i, lead in enumerate(st.session_state['latest_leads']):
            name = f"{lead.get('firstName', '')} {lead.get('lastName', '')}".strip()
            
            # Safely extract company name from currentPositions array
            current_positions = lead.get('currentPositions', [])
            company = current_positions[0].get('companyName', 'Unknown') if current_positions else 'Unknown'
            
            # Safely extract email from emails array
            emails_list = lead.get('emails', [])
            email = emails_list[0].get('email', '') if emails_list else ''
            
            drafted_email = lead.get('drafted_email', 'No email drafted.')
            
            with st.expander(f"✉️ {name} @ {company} ({email or 'No Verifiable Email Address'})", expanded=False):
                st.markdown("**Generated Email Preview:**")
                st.text_area(label="Draft Content", value=drafted_email, height=200, disabled=True, key=f"draft_{i}")
                
                if email and gmail:
                    col_send, col_space = st.columns([1, 4])
                    with col_send:
                         if st.button("🚀 Send Immediately", key=f"send_btn_{i}"):
                              lines = drafted_email.split("\n", 1)
                              subj = "Quick thought"
                              body = drafted_email
                              if len(lines) > 0 and lines[0].startswith("Subject:"):
                                   subj = lines[0].replace("Subject:", "").strip()
                                   body = lines[1].strip() if len(lines) > 1 else body
                              try:
                                   gmail.send_email_directly(email, subj, body)
                                   st.toast("✅ Message Dispatched Successfully!")
                                   st.success("Message Dispatched!")
                              except Exception as e:
                                   st.error(f"Failed to dispatch: {e}")
                elif not email:
                    st.warning("Dispatch blocked: Security rules prevent sending without a verified email.")
                elif not gmail:
                    st.warning("Gmail not authenticated.")

elif page == "🗺️ Local Businesses":
    st.markdown("<p style='color: #8b949e;'>Scrape and enrich high-value brick-and-mortar storefronts natively from Google Maps.</p>", unsafe_allow_html=True)
    with st.form("maps_form"):
        col1, col2 = st.columns(2)
        with col1:
            zipcodes = st.text_input("📍 Locations / Zip Codes", placeholder="e.g. 10001, Brooklyn NY, Austin TX")
            categories = st.text_input("🏢 Target Categories", placeholder="e.g. Architect, Plumber, Private Equity")
        with col2:
            st.markdown("##### 🚦 Hard Filters")
            min_rating = st.slider("⭐ Minimum Star Rating Allowed", min_value=1.0, max_value=5.0, value=4.0, step=0.1)
            min_reviews = st.number_input("📝 Minimum Review Count", min_value=0, max_value=10000, value=10)
            must_have_website = st.toggle("🌐 Require Active Website", value=True)
            
        maps_submit_btn = st.form_submit_button("Initiate Spatial Discovery 🗺️")
    
    if maps_submit_btn:
        final_key = os.getenv('GOOGLE_MAPS_API_KEY')
        if not final_key:
            st.error("Missing Google Maps API Key in .env!")
        elif not zipcodes or not categories:
            st.warning("Please provide at least one Location and Category.")
        else:
            status_container = st.container()
            progress_bar = st.progress(0)
            with status_container.status("Connecting to Spatial Data...", expanded=True) as status:
                try:
                    maps_pipeline = MapsPipeline(api_key=final_key)
                    def maps_callback(msg, step=None):
                        st.write(msg)
                        if step == "init": progress_bar.progress(10)
                        elif step == "scrape": progress_bar.progress(50)
                        elif step == "scrape_done": progress_bar.progress(70)
                        elif step == "save": progress_bar.progress(90)
                        elif step == "process_done": progress_bar.progress(95)
                        elif step == "error": 
                             status.update(label="System Error", state="error", expanded=True)
                             progress_bar.progress(100)
                             
                    status.update(label="Executing High-Volume Spatial Pipeline...", state="running")
                    time_start = time.time()
                    filters = {"min_rating": min_rating, "min_reviews": min_reviews, "must_have_website": must_have_website}
                    leads_added = maps_pipeline.run(zipcodes, categories, filters, progress_callback=maps_callback)
                    duration = round(time.time() - time_start, 1)
                    progress_bar.progress(100)
                    status.update(label=f"Extraction Complete! ({duration}s)", state="complete", expanded=False)
                    st.success(f"🎉 Successfully enriched {leads_added} highly-rated local businesses!")
                    st.toast("✅ Spatial Pipeline Finished!")
                except Exception as e:
                    st.error(f"Pipeline crashed abruptly: {str(e)}")
                    status.update(label="System Failure", state="error", expanded=True)

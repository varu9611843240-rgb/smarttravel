import streamlit as st
import json
from groq import Groq

# ──────────────────────────────────────────────────────────────────────
# 🛠️ CONFIGURATION & API INITIALIZATION
# ──────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Smart Travel Planner Agent",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Fetch API key securely from Streamlit secrets
API_KEY = st.secrets.get("GROQ_API_KEY")

if not API_KEY:
    st.error("🔑 Groq API Key missing! Please add `GROQ_API_KEY` to your Streamlit App Secrets.")
    st.stop()

try:
    client = Groq(api_key=API_KEY)
except Exception as e:
    st.error(f"Failed to initialize Groq Client. Please check your API key. Error: {e}")

SYSTEM_PROMPT = """You are an expert travel concierge agent. Given a city and a total budget (in USD),
build a detailed 2-day budget itinerary using your knowledge of the city.

Output a structured JSON object (and ONLY that JSON — no markdown fences,
no extra text before or after) with this exact schema:

{
  "city": "string",
  "budget_usd": number,
  "currency_tip": "string (local currency and rough exchange)",
  "weather_summary": "string",
  "budget_breakdown": {
    "accommodation": number,
    "food": number,
    "transport": number,
    "activities": number,
    "buffer": number
  },
  "local_events": [
    {"name": "string", "date_or_period": "string", "cost": "string", "note": "string"}
  ],
  "day1": {
    "theme": "string",
    "morning":   {"time": "string", "activity": "string", "place": "string", "cost_usd": number, "tip": "string"},
    "lunch":     {"time": "string", "activity": "string", "place": "string", "cost_usd": number, "tip": "string"},
    "afternoon": {"time": "string", "activity": "string", "place": "string", "cost_usd": number, "tip": "string"},
    "evening":   {"time": "string", "activity": "string", "place": "string", "cost_usd": number, "tip": "string"}
  },
  "day2": {
    "theme": "string",
    "morning":   {"time": "string", "activity": "string", "place": "string", "cost_usd": number, "tip": "string"},
    "lunch":     {"time": "string", "activity": "string", "place": "string", "cost_usd": number, "tip": "string"},
    "afternoon": {"time": "string", "activity": "string", "place": "string", "cost_usd": number, "tip": "string"},
    "evening":   {"time": "string", "activity": "string", "place": "string", "cost_usd": number, "tip": "string"}
  },
  "money_saving_hacks": ["string", "string", "string"],
  "emergency_contacts": {"tourist_helpline": "string", "local_emergency": "string"}
}"""

def run_agent(city: str, budget: float) -> dict:
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": f"Plan a 2-day budget trip to {city} with a total budget of ${budget} USD. Return ONLY the JSON itinerary."}
        ],
        temperature=0.7,
        max_tokens=4096,
    )

    final_text = response.choices[0].message.content.strip()

    if final_text.startswith("```"):
        final_text = "\n".join(
            line for line in final_text.splitlines()
            if not line.strip().startswith("```")
        ).strip()

    return json.loads(final_text)

# ──────────────────────────────────────────────────────────────────────
# UI RENDERING FUNCTIONS
# ──────────────────────────────────────────────────────────────────────
def display_itinerary_ui(data: dict):
    st.title(f"✈️ {data['city'].upper()} Itinerary")
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric(label="Total Budget Provided", value=f"${data['budget_usd']}")
        st.info(f"ℹ️ **Currency Tip:** {data.get('currency_tip', 'N/A')}")
    with col2:
        st.subheader("🌦️ Weather Summary")
        st.write(data.get('weather_summary', 'N/A'))
        
    st.divider()

    st.subheader("💰 Budget Breakdown Allocation")
    bd = data.get("budget_breakdown", {})
    if bd:
        cols = st.columns(len(bd))
        icons = {"accommodation": "🏨", "food": "🍜", "transport": "🚌", "activities": "🎭", "buffer": "🛡️"}
        for idx, (category, amount) in enumerate(bd.items()):
            with cols[idx]:
                st.metric(label=f"{icons.get(category, '•')} {category.title()}", value=f"${amount:.0f}")
                
    st.divider()

    events = data.get("local_events", [])
    if events:
        st.subheader("🎉 Ongoing / Upcoming Local Events")
        st.table(events)
        st.divider()

    day_slots = ["morning", "lunch", "afternoon", "evening"]
    slot_emojis = {"morning": "🌅", "lunch": "🍽️", "afternoon": "🌇", "evening": "🌙"}
    
    day1_col, day2_col = st.columns(2)

    with day1_col:
        st.header(f"📅 Day 1 — {data['day1'].get('theme', '')}")
        for slot in day_slots:
            slot_data = data['day1'].get(slot, {})
            with st.expander(f"{slot_emojis[slot]} {slot.title()} ({slot_data.get('time', '')}) - {slot_data.get('activity', 'No Activity')}", expanded=True):
                st.markdown(f"**📍 Place:** {slot_data.get('place', 'N/A')}")
                st.markdown(f"**💵 Cost:** ${slot_data.get('cost_usd', 0)}")
                st.markdown(f"**💡 Tip:** {slot_data.get('tip', 'None')}")

    with day2_col:
        st.header(f"📅 Day 2 — {data['day2'].get('theme', '')}")
        for slot in day_slots:
            slot_data = data['day2'].get(slot, {})
            with st.expander(f"{slot_emojis[slot]} {slot.title()} ({slot_data.get('time', '')}) - {slot_data.get('activity', 'No Activity')}", expanded=True):
                st.markdown(f"**📍 Place:** {slot_data.get('place', 'N/A')}")
                st.markdown(f"**💵 Cost:** ${slot_data.get('cost_usd', 0)}")
                st.markdown(f"**💡 Tip:** {slot_data.get('tip', 'None')}")

    st.divider()

    hacks_col, emerg_col = st.columns(2)
    
    with hacks_col:
        st.subheader("🪙 Money-Saving Hacks")
        for hack in data.get("money_saving_hacks", []):
            st.success(hack)
            
    with emerg_col:
        st.subheader("🆘 Emergency Contacts")
        ec = data.get("emergency_contacts", {})
        for k, v in ec.items():
            st.error(f"**{k.replace('_',' ').title()}:** {v}")

# ──────────────────────────────────────────────────────────────────────
# MAIN STREAMLIT APP ENTRYPOINT
# ──────────────────────────────────────────────────────────────────────
def main():
    st.sidebar.title("🌍 Smart Travel Planner")
    st.sidebar.markdown("Powered by **Groq + LLaMA 3.3**")
    
    city = st.sidebar.text_input("Destination City:", placeholder="e.g., Paris, Tokyo, New York").strip()
    budget = st.sidebar.number_input("Total Budget (USD):", min_value=10.0, max_value=10000.0, value=500.0, step=50.0)
    
    generate_btn = st.sidebar.button("Generate Itinerary ✈️", use_container_width=True)

    if generate_btn:
        if not city:
            st.sidebar.warning("Please specify a destination city!")
            return
            
        with st.spinner(f"🤖 Agent is mapping out your trip to {city}... Please wait."):
            try:
                itinerary = run_agent(city, budget)
                st.session_state['current_itinerary'] = itinerary
            except json.JSONDecodeError as e:
                st.error(f"❌ Failed to decode the parsed JSON model response: {e}")
            except Exception as e:
                st.error(f"❌ Error during generation: {e}")

    if 'current_itinerary' in st.session_state:
        display_itinerary_ui(st.session_state['current_itinerary'])
    else:
        st.title("🌍 Smart Travel Planner Agent")
        st.info("👈 Use the sidebar panel to select your destination city and travel budget to start your planning!")

if __name__ == "__main__":
    main()

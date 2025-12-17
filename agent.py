"""
Smart Travel Packing Assistant
Direct LLM approach with structured parsing (more reliable than agents)
"""

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
import requests
import os
import sys
import re
from dotenv import load_dotenv

load_dotenv()

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_weather(destination: str) -> str:
    """Fetch current weather condition for a destination city."""
    try:
        url = f"https://wttr.in/{destination}?format=j1"
        r = requests.get(url, timeout=10)
        data = r.json()
        return data["current_condition"][0]["weatherDesc"][0]["value"]
    except Exception:
        return "moderate"


def generate_packing_list(
    destination: str = "Unknown",
    trip_days: int = 3,
    weather: str = "moderate",
    trip_type: str = "leisure"
) -> str:
    """Generate a comprehensive packing list."""

    clothes = [
        f"{trip_days} Tops",
        f"{trip_days} Underwear",
        f"{max(1, trip_days // 2)} Bottoms",
        "Comfortable clothes",
        "Walking shoes"
    ]

    weather_items = []
    w = weather.lower()

    if "rain" in w or "shower" in w:
        weather_items += ["Rain jacket", "Waterproof shoes", "Umbrella", "Dry bags"]
    if "cold" in w or "snow" in w or "winter" in w or "mountain" in destination.lower():
        weather_items += ["Warm jacket", "Sweater", "Thermal wear", "Gloves", "Scarf"]
    if "hot" in w or "sunny" in w or "summer" in w:
        weather_items += ["Sunscreen", "Sunglasses", "Hat", "Light clothing"]

    trip_items = []
    t = trip_type.lower()

    if "business" in t:
        trip_items += ["Formal wear", "Laptop", "Documents", "Business cards"]
    elif "adventure" in t or "hiking" in t:
        trip_items += ["Hiking shoes", "First aid kit", "Backpack", "Water bottle"]
    else:
        trip_items += ["Casual wear", "Snacks", "Power bank", "Camera"]

    carry_on = [
        "ID / Passport / Driving License",
        "Phone & charger",
        "Wallet & cards",
        "Medications",
        "Emergency contacts",
        "Travel documents"
    ]

    checked_bag = clothes + weather_items + trip_items + ["Toiletries", "Extra shoes"]

    return f"""🧳 SMART TRAVEL PACKING LIST

📍 Destination: {destination}
🗓 Duration: {trip_days} day(s)
🌤 Weather: {weather}
🎒 Trip type: {trip_type}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📦 CARRY-ON ESSENTIALS:
{chr(10).join('  • ' + item for item in carry_on)}

🧳 CHECKED BAG:
{chr(10).join('  • ' + item for item in checked_bag)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⏰ BEFORE YOU LEAVE:
  • Check vehicle (fuel, brakes, tyres)
  • Download offline maps
  • Enable weather alerts
  • Save emergency roadside numbers
  • Charge all devices
  • Notify bank of travel

✈️ Have a wonderful trip to {destination}!"""


# =============================================================================
# PARSING USER INPUT
# =============================================================================

def extract_trip_details(user_input: str, llm) -> dict:
    """Use LLM to extract structured trip details from natural language."""
    
    system_prompt = """You are a travel data extractor. Extract trip details from user input.

OUTPUT FORMAT (one per line):
DESTINATION: <city/country>
DAYS: <number>
WEATHER: <weather condition or "unknown">
TYPE: <business/leisure/adventure>

Rules:
- If destination is missing, use "Unknown destination"
- If days is missing, use 3
- If weather is missing, use "unknown"
- If type is missing, use "leisure"
- Be generous with interpretation
- Output ONLY the 4 lines above, nothing else

Examples:
Input: "I want to go to Paris for 5 days"
Output:
DESTINATION: Paris
DAYS: 5
WEATHER: unknown
TYPE: leisure

Input: "Business trip to Tokyo"
Output:
DESTINATION: Tokyo
DAYS: 3
WEATHER: unknown
TYPE: business"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_input)
    ]
    
    response = llm.invoke(messages)
    text = response.content.strip()
    
    # Parse the structured output
    destination = "Unknown"
    days = 3
    weather = "unknown"
    trip_type = "leisure"
    
    for line in text.split('\n'):
        line = line.strip()
        if line.startswith("DESTINATION:"):
            destination = line.split(":", 1)[1].strip()
        elif line.startswith("DAYS:"):
            try:
                days = int(re.search(r'\d+', line).group())
            except:
                days = 3
        elif line.startswith("WEATHER:"):
            weather = line.split(":", 1)[1].strip()
        elif line.startswith("TYPE:"):
            trip_type = line.split(":", 1)[1].strip()
    
    return {
        "destination": destination,
        "days": days,
        "weather": weather,
        "trip_type": trip_type
    }


# =============================================================================
# MEMORY
# =============================================================================

chat_history = []

# =============================================================================
# MAIN CHAT FUNCTION
# =============================================================================

def create_agent():
    """Returns LLM instance (simpler than full agent)."""
    return ChatGroq(
        model_name="llama-3.3-70b-versatile",
        temperature=0.3,
        max_tokens=1500
    )


def chat(user_input: str, llm):
    """Process user input and generate packing list."""
    
    global chat_history
    
    # Step 1: Extract trip details using LLM
    details = extract_trip_details(user_input, llm)
    
    # Step 2: Get weather if needed
    if details["weather"] == "unknown" and details["destination"] != "Unknown":
        details["weather"] = get_weather(details["destination"])
    
    # Step 3: Generate packing list
    packing_list = generate_packing_list(
        destination=details["destination"],
        trip_days=details["days"],
        weather=details["weather"],
        trip_type=details["trip_type"]
    )
    
    # Update history
    chat_history.append(("human", user_input))
    chat_history.append(("assistant", packing_list))
    chat_history = chat_history[-20:]
    
    return packing_list


if __name__ == "__main__":
    
    if not os.getenv("GROQ_API_KEY"):
        print("❌ GROQ_API_KEY missing")
        sys.exit(1)
    
    llm = create_agent()
    print("🧳 Smart Travel Packing Assistant Ready!\n")
    
    while True:
        q = input("You: ")
        if q.lower() in ["exit", "quit"]:
            break
        print("\n" + chat(q, llm) + "\n")
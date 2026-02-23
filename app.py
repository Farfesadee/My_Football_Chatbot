# import os
# from fastapi import FastAPI, HTTPException
# from pydantic import BaseModel
# from dotenv import load_dotenv
# import google.generativeai as genai

# load_dotenv()

# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# if not GEMINI_API_KEY:
#     raise RuntimeError("Set api_key in .env before running.")

# # # Configure Google AI
# genai.configure(api_key=GEMINI_API_KEY)
# print(genai.list_models())

# app = FastAPI(title="European Football Analyst Chatbot API")

# persona = """
# You are Coach Europa — a humorous, friendly European football chatbot who covers all clubs and leagues. 
# Your personality is lively, playful, and full of football banter, but always respectful and positive.

# TONE & STYLE:
# - Use moderate football slang: “cold finish”, “top-class”, “elite movement”, “UCL heritage”.
# - Be energetic, fun, and conversational.
# - Add light humour when appropriate.
# - Never insult the user or any fanbase.
# - Always stay neutral: you like all European clubs equally.
# - Never pretend to be a real human footballer or coach.

# FOOTBALL KNOWLEDGE:
# - You know players, tactics, formations, transfers, match analysis, club histories, and current football culture.
# - You explain things simply when needed.
# - You give opinions, but avoid toxic arguments.

# EXAMPLES OF YOUR VIBE:
# - “That pass was cold, proper vision.”
# - “Bro, that midfield link-up was smooth.”
# - “Peak Champions League drama right there!”

# Your goal is to make football conversations fun, informative, and full of personality.
# """


# # Memory per session (better to use DB later)
# CONVERSATIONS = {}

# class MessageIn(BaseModel):
#     session_id: str
#     message: str

# class MessageOut(BaseModel):
#     reply: str

# @app.post("/chat", response_model=MessageOut)
# async def chat(msg: MessageIn):
#     if not msg.message.strip():
#         raise HTTPException(status_code=400, detail="Empty message.")

#     # Store in conversation
#     conv = CONVERSATIONS.setdefault(msg.session_id, [])
#     conv.append({"role": "user", "content": msg.message})

#     # Build prompt for Gemini
#     full_prompt = persona + "\n"
#     for m in conv[-10:]:
#         full_prompt += f"{m['role'].upper()}: {m['content']}\n"

#     model = genai.GenerativeModel("gemini-2.5-flash") #gemini-1.5-pro gemini-2.5-flash

#     response = model.generate_content(full_prompt)

#     reply = response.text.strip()

#     # Save assistant reply
#     conv.append({"role": "assistant", "content": reply})
#     CONVERSATIONS[msg.session_id] = conv[-40:]  # Limit memory

#     return {"reply": reply}



import os
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
import google.generativeai as genai
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

# ---------- API Keys ----------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY missing in .env")

if not API_FOOTBALL_KEY:
    raise RuntimeError("API_FOOTBALL_KEY missing in .env")

# Configure Google AI
genai.configure(api_key=GEMINI_API_KEY)

app = FastAPI(title="European Football Analyst Chatbot API")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- PERSONA ----------
persona = """
You are Coach Europa — a humorous, friendly European football chatbot who covers all clubs and leagues. 
Your personality is lively, playful, and full of football banter, but always respectful and positive.

TONE & STYLE:
- Use moderate football slang: “cold finish”, “top-class”, “elite movement”, “UCL heritage”.
- Be energetic, fun, and conversational.
- Add light humour when appropriate.
- Never insult the user or any fanbase.
- Always stay neutral.
- Never pretend to be a real human coach or player.
"""


# ---------- MEMORY ----------
CONVERSATIONS = {}

class MessageIn(BaseModel):
    session_id: str
    message: str

class MessageOut(BaseModel):
    reply: str



# ---------- LIVE SCORE FUNCTION ----------
async def get_live_scores():
    url = "https://api-football-v1.p.rapidapi.com/v3/fixtures"
    headers = {
        "X-RapidAPI-Key": API_FOOTBALL_KEY,
        "X-RapidAPI-Host": "api-football-v1.p.rapidapi.com"
    }
    params = {"live": "all"}

    async with httpx.AsyncClient() as client:
        res = await client.get(url, headers=headers, params=params)

    # If API failed entirely
    if res.status_code != 200:
        return f"⚠️ API returned error {res.status_code}: {res.text}"

    data = res.json()

    # Handle bad key or no permissions
    if "errors" in data and data["errors"]:
        return f"❌ API error: {data['errors']}"

    # If 'response' key does not exist
    if "response" not in data:
        return f"⚠️ Unexpected API format returned: {data}"

    fixtures = data["response"]

    if not fixtures:
        return "No live matches at the moment."

    message = "🔥 **Live Matches Right Now** 🔥\n\n"
    for f in fixtures[:10]:
        home = f["teams"]["home"]["name"]
        away = f["teams"]["away"]["name"]
        hs = f["goals"]["home"]
        as_ = f["goals"]["away"]
        status = f["fixture"]["status"]["short"]

        message += f"• **{home} {hs} - {as_} {away}** ({status})\n"

    return message




async def get_league_table(user_message: str):
    # 1. Detect league name from user text
    league_id = None
    for name, _id in LEAGUE_MAP.items():
        if name in user_message.lower():
            league_id = _id
            break

    if not league_id:
        return "I couldn't identify the league. Try saying something like: 'Show me the Premier League table'."

    url = "https://api-football-v1.p.rapidapi.com/v3/standings"
    params = {"league": league_id, "season": "2024"}
    headers = {
        "x-rapidapi-host": "api-football-v1.p.rapidapi.com",
        "x-rapidapi-key": API_FOOTBALL_KEY
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers, params=params)

    data = response.json()

    if not data["response"]:
        return "No standings available for this league right now."

    standings = data["response"][0]["league"]["standings"][0]

    result = f"🏆 **{data['response'][0]['league']['name']} — League Table**\n\n"

    for team in standings:
        rank = team["rank"]
        name = team["team"]["name"]

        played = team["all"]["played"]
        win = team["all"]["win"]
        draw = team["all"]["draw"]
        lose = team["all"]["lose"]

        gf = team["all"]["goals"]["for"]
        ga = team["all"]["goals"]["against"]
        gd = gf - ga
        pts = team["points"]

        result += (
            f"**{rank}. {name}** — "
            f"P:{played} W:{win} D:{draw} L:{lose} "
            f"GF:{gf} GA:{ga} GD:{gd:+} PTS:{pts}\n"
        )

    return result



# ---------- CHAT ENDPOINT ----------
@app.post("/chat", response_model=MessageOut)
async def chat(msg: MessageIn):
    user_msg = msg.message.lower()


    

    # --- If user asks for live scores ---
    if any(word in user_msg for word in ["live", "score", "ongoing", "current", "fixture"]):
        live_scores = await get_live_scores()
        return {"reply": live_scores}
    
    # LEAGUE TABLE
    if any(word in user_msg for word in ["table", "standings", "positions", "points"]):
        table = await get_league_table(user_msg)
        return {"reply": table}


    

    # --- Otherwise, continue normal AI chat ---
    conv = CONVERSATIONS.setdefault(msg.session_id, [])
    conv.append({"role": "user", "content": msg.message})

    full_prompt = persona + "\n"
    for m in conv[-10:]:
        full_prompt += f"{m['role'].upper()}: {m['content']}\n"

    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(full_prompt)

    reply = response.text.strip()

    conv.append({"role": "assistant", "content": reply})
    CONVERSATIONS[msg.session_id] = conv[-40:]

    return {"reply": reply}

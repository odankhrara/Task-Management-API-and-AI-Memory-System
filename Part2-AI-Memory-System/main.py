from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
from pymongo import MongoClient
from datetime import datetime
import os
import requests
import numpy as np
from dotenv import load_dotenv

load_dotenv()

# Configuration
MONGODB_URI = os.getenv("MONGODB_URI")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
CHAT_MODEL = os.getenv("CHAT_MODEL", "phi3:mini")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
SHORT_TERM_N = int(os.getenv("SHORT_TERM_N", "8"))
SUMMARIZE_EVERY = int(os.getenv("SUMMARIZE_EVERY_USER_MSGS", "3"))
TOP_K_EPISODES = int(os.getenv("TOP_K_EPISODES", "5"))

# MongoDB Setup
client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
db = client["taskmanager"]
messages_coll = db["messages"]
summaries_coll = db["summaries"]
episodes_coll = db["episodes"]

# Create indexes
messages_coll.create_index([("user_key", 1), ("session_key", 1), ("created_at", -1)])
summaries_coll.create_index([("user_key", 1), ("scope", 1), ("created_at", -1)])
episodes_coll.create_index([("user_key", 1)])

app = FastAPI(title="AI Memory System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class ChatRequest(BaseModel):
    user_id: str
    session_id: Optional[str] = None
    message: str

class ChatResponse(BaseModel):
    reply: str
    used_short_term: List[Dict]
    used_long_term_summary: Optional[str]
    used_episodic: List[str]

# Helper Functions
def call_ollama_chat(messages: List[Dict]) -> str:
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={"model": CHAT_MODEL, "messages": messages, "stream": False},
            timeout=120
        )
        return response.json()["message"]["content"]
    except Exception as e:
        return f"Error: {str(e)}"

def get_embedding(text: str) -> List[float]:
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/embeddings",
            json={"model": EMBED_MODEL, "prompt": text},
            timeout=60
        )
        return response.json()["embedding"]
    except:
        return [0.0] * 768

def cosine_similarity(a: List[float], b: List[float]) -> float:
    a_np = np.array(a)
    b_np = np.array(b)
    dot = np.dot(a_np, b_np)
    norm_a = np.linalg.norm(a_np)
    norm_b = np.linalg.norm(b_np)
    return float(dot / (norm_a * norm_b)) if norm_a and norm_b else 0.0

# Endpoints
@app.get("/")
def root():
    return {"message": "AI Memory System", "endpoints": ["/api/chat", "/api/memory/{user_id}", "/api/aggregate/{user_id}"]}

@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    user_id = req.user_id
    session_id = req.session_id or user_id
    user_message = req.message
    
    # Save user message
    messages_coll.insert_one({
        "user_key": user_id,
        "session_key": session_id,
        "role": "user",
        "content": user_message,
        "created_at": datetime.utcnow()
    })
    
    # Get short-term memory
    short_term = list(messages_coll.find(
        {"session_key": session_id},
        {"_id": 0, "role": 1, "content": 1}
    ).sort("created_at", -1).limit(SHORT_TERM_N))
    short_term.reverse()
    
    # Get long-term summaries
    session_summary = summaries_coll.find_one(
        {"user_key": user_id, "session_key": session_id, "scope": "session"},
        sort=[("created_at", -1)]
    )
    user_summary = summaries_coll.find_one(
        {"user_key": user_id, "scope": "user"},
        sort=[("created_at", -1)]
    )
    
    # Get episodic memory
    query_emb = get_embedding(user_message)
    all_episodes = list(episodes_coll.find({"user_key": user_id}))
    
    scored = []
    for ep in all_episodes:
        if ep.get("embedding"):
            sim = cosine_similarity(query_emb, ep["embedding"])
            scored.append((sim * ep.get("importance", 0.5), ep["fact"]))
    
    scored.sort(reverse=True)
    top_episodes = [fact for _, fact in scored[:TOP_K_EPISODES]]
    
    system_msg = "You are a helpful AI assistant with memory capabilities."
    context_parts = []
    
    if user_summary:
        context_parts.append(f"User Profile: {user_summary['text']}")
    if session_summary:
        context_parts.append(f"Session Context: {session_summary['text']}")
    if top_episodes:
        context_parts.append(f"Relevant Facts: {'; '.join(top_episodes)}")
    
    full_context = "\n\n".join(context_parts)
    
    prompt_messages = [{"role": "system", "content": system_msg + "\n\n" + full_context}]
    for msg in short_term[-6:]:
        prompt_messages.append(msg)
    prompt_messages.append({"role": "user", "content": user_message})
    
    reply = call_ollama_chat(prompt_messages)
    
    messages_coll.insert_one({
        "user_key": user_id,
        "session_key": session_id,
        "role": "assistant",
        "content": reply,
        "created_at": datetime.utcnow()
    })
    
    # Extract episodes (simplified)
    fact = f"User said: {user_message[:50]}"
    episodes_coll.insert_one({
        "user_key": user_id,
        "session_key": session_id,
        "fact": fact,
        "importance": 0.7,
        "embedding": query_emb,
        "created_at": datetime.utcnow()
    })
    
    # Check if summarization needed
    user_msg_count = messages_coll.count_documents({"session_key": session_id, "role": "user"})
    
    if user_msg_count % SUMMARIZE_EVERY == 0:
        recent = list(messages_coll.find({"session_key": session_id}).sort("created_at", -1).limit(20))
        recent.reverse()
        conv_text = "\n".join([f"{m['role']}: {m['content']}" for m in recent])
        
        summary_prompt = [
            {"role": "system", "content": "Summarize this conversation in 3-5 bullet points."},
            {"role": "user", "content": conv_text}
        ]
        summary = call_ollama_chat(summary_prompt)
        
        summaries_coll.insert_one({
            "user_key": user_id,
            "session_key": session_id,
            "scope": "session",
            "text": summary,
            "created_at": datetime.utcnow()
        })
    
    return ChatResponse(
        reply=reply,
        used_short_term=short_term,
        used_long_term_summary=session_summary["text"] if session_summary else None,
        used_episodic=top_episodes
    )

@app.get("/api/memory/{user_id}")
def get_memory(user_id: str):
    session_id = user_id
    messages = list(messages_coll.find({"session_key": session_id}, {"_id": 0}).sort("created_at", -1).limit(16))
    messages.reverse()
    
    session_sum = summaries_coll.find_one({"user_key": user_id, "scope": "session"}, {"_id": 0}, sort=[("created_at", -1)])
    user_sum = summaries_coll.find_one({"user_key": user_id, "scope": "user"}, {"_id": 0}, sort=[("created_at", -1)])
    
    episodes = list(episodes_coll.find({"user_key": user_id}, {"_id": 0, "fact": 1}).sort("created_at", -1).limit(20))
    
    return {
        "short_term": messages,
        "long_term_session_summary": session_sum["text"] if session_sum else None,
        "long_term_user_summary": user_sum["text"] if user_sum else None,
        "episodic": [e["fact"] for e in episodes]
    }

@app.get("/api/aggregate/{user_id}")
def get_aggregate(user_id: str):
    pipeline = [
        {"$match": {"user_key": user_id}},
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}}, "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}}
    ]
    by_day = {doc["_id"]: doc["count"] for doc in messages_coll.aggregate(pipeline)}
    
    summaries = list(summaries_coll.find({"user_key": user_id}, {"_id": 0, "text": 1}).sort("created_at", -1).limit(3))
    
    return {
        "by_day": by_day,
        "recent_summaries": [s["text"] for s in summaries]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

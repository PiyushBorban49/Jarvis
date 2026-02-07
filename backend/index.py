import sys
import asyncio

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    print(f"DEBUG: Set WindowsProactorEventLoopPolicy. Current loop: {type(asyncio.get_event_loop_policy()).__name__}")

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import traceback
import os
import edge_tts
import uuid
from main import JarvisState, mainGraph


app = FastAPI()
from routers import settings
app.include_router(settings.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    query: str

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    try:
        print(f"Received request: {request.query}")
        
        graph = mainGraph()
        
        initial_state = {"userQuery": request.query}
        
        print("Invoking graph...")
        # Use ainvoke because the graph now contains async nodes (web_function)
        final_state = await graph.ainvoke(initial_state)
        print("Graph invocation complete.")
        return {"status": "success", "final_state": final_state}
    except Exception as e:
        print("Error in chat_endpoint:")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=traceback.format_exc())


AUDIO_DIR = "audio"
os.makedirs(AUDIO_DIR, exist_ok=True)

VOICE = "en-US-ChristopherNeural"  # Change voice if needed


@app.post("/tts")
async def tts(data: dict):
    text = data.get("text", "")
    if not text:
        return {"error": "No text provided"}

    filename = f"{uuid.uuid4()}.mp3"
    filepath = os.path.join(AUDIO_DIR, filename)

    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(filepath)

    return {"audio_url": f"/audio/{filename}"}


@app.get("/audio/{filename}")
def get_audio(filename: str):
    path = os.path.join(AUDIO_DIR, filename)
    return FileResponse(path, media_type="audio/mpeg")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)


from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import sys
import os
import asyncio
from typing import Optional, Dict, Any

# Add backend directory to sys.path to identify modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from subgraphs.web_control import build_web_graph

app = FastAPI(title="Moltbot Local Server")

class ChatRequest(BaseModel):
    message: str

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "moltbot-local"}

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    """
    Execute a browser task using the web_control graph.
    """
    try:
        print(f"Processing Moltbot task: {request.message}")
        graph = build_web_graph()
        
        # Invoke the graph asynchronously
        # Note: web_control.py is async compatible
        result = await graph.ainvoke({"query": request.message})
        
        # Extract meaningful response
        context = result.get("context_results", {})
        
        # Format a friendly response string
        response_text = "Task completed."
        if context:
            details = []
            for k, v in context.items():
                if isinstance(v, str) and len(v) > 200:
                    v = v[:200] + "..."
                details.append(f"{k}: {v}")
            response_text = f"Keep this summary: {'; '.join(details)}"
            
        return {
            "response": response_text,
            "message": response_text,
            "data": context
        }
        
    except Exception as e:
        print(f"Error executing task: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # Run looking like the original moltbot service
    # Disable access log to keep console clean if needed, 
    # but helpful for debugging now.
    uvicorn.run(app, host="0.0.0.0", port=3000)

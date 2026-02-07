from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import Literal, Optional, TypedDict
import os
import cv2
import base64
import time
from dotenv import load_dotenv
import ast
import mss
import numpy as np

load_dotenv()

class VisionState(TypedDict):
    workflow: Optional[list[Literal["capture_image", "capture_screen", "analyze_scene", "face_check"]]]
    query: Optional[str]
    result: Optional[str]
    image_path: Optional[str]

def generate_commands(state: VisionState):
    query = state['query']
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are a vision control agent.
    Your task is to convert the user's query into a sequence of vision-related commands.
    
    Available commands:
    - capture_image: Capture an image from the webcam.
    - capture_screen: Capture a screenshot of the computer screen.
    - analyze_scene: Analyze the captured image (or screenshot) using a Vision AI.
    - face_check: Check for known faces (Mock/Placeholder).
    
    User Query: {query}
    
    Rules:
    1. Return ONLY a python list of strings.
    2. Usually 'capture_image' is needed before 'analyze_scene'.
    
    Example: ["capture_image", "analyze_scene"]
    """
    
    response = llm.invoke(prompt)
    content_resp = response.content.strip()
    
    workflow = []
    try:
        if "```" in content_resp:
            content_resp = content_resp.split("```")[1].strip()
        workflow = ast.literal_eval(content_resp)
        if not isinstance(workflow, list):
            workflow = []
    except:
        workflow = ["capture_image", "analyze_scene"] # Default to looking
        
    return {"workflow": workflow}


def router(state: VisionState) -> Command[Literal["capture_image", "capture_screen", "analyze_scene", "face_check", "__end__"]]:
    lt = state.get('workflow', [])
    curr_task = lt[0]
    remaining = lt[1:]
    return Command(goto=curr_task, update={"workflow": remaining})


def capture_image(state: VisionState):
    print("Capturing image from webcam...")
    try:
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
             return {"result": "Error: Could not open webcam."}
        
        ret, frame = cap.read()
        cap.release()
        
        if ret:
            path = "temp_vision.jpg"
            cv2.imwrite(path, frame)
            return {"image_path": path, "result": "Image captured."}
        else:
            return {"result": "Error: Could not read frame."}
    except Exception as e:
        return {"result": f"Error capturing image: {e}"}


def capture_screen(state: VisionState):
    print("Capturing screen...")
    try:
        with mss.mss() as sct:
            # Capture the first monitor
            monitor = sct.monitors[1]
            path = "temp_vision.jpg"
            sct.shot(mon=1, output=path)
            return {"image_path": path, "result": "Screen captured."}
    except Exception as e:
        return {"result": f"Error capturing screen: {e}"}


def analyze_scene(state: VisionState):
    image_path = state.get("image_path")
    if not image_path or not os.path.exists(image_path):
        return {"result": "No image to analyze."}
        
    print("Analyzing scene...")
    try:
        # Encode image
        with open(image_path, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
            
        client = ChatGroq(model="llama-3.2-11b-vision-preview", api_key=os.getenv("GROQ_API_KEY"))
        
        msg = [
            {
                "role": "user", 
                "content": [
                    {"type": "text", "text": "Describe what you see in this image in detail."},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{encoded_string}"
                        }
                    }
                ]
            }
        ]
        
        # Using invoke with complex content
        # Note: LangChain ChatGroq implementation might vary, ensuring direct client usage if needed or using invoke
        # For simplicity, let's assume ChatGroq handles it or fallback to direct Groq client
        
        from groq import Groq
        g_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        chat_completion = g_client.chat.completions.create(
            messages=msg,
            model="llama-3.2-11b-vision-preview",
        )
        
        description = chat_completion.choices[0].message.content
        return {"result": f"I see: {description}"}
        
    except Exception as e:
        return {"result": f"Error analyzing image: {e}"}

def face_check(state: VisionState):
    # Placeholder for Face Recognition
    return {"result": "Face recognition not yet trained. assuming User."}

def review(state: VisionState) -> Command[Literal['router', '__end__']]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    else:
        return Command(goto="__end__")

def build_vision_graph():
    graph = StateGraph(VisionState)
    
    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router", router)
    graph.add_node("capture_image", capture_image)
    graph.add_node("capture_screen", capture_screen)
    graph.add_node("analyze_scene", analyze_scene)
    graph.add_node("face_check", face_check)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    graph.add_edge("capture_image", "review")
    graph.add_edge("capture_screen", "review")
    graph.add_edge("analyze_scene", "review")
    graph.add_edge("face_check", "review")
    
    graph.add_edge("review", END)
    
    return graph.compile()

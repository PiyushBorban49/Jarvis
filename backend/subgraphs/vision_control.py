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
import json

load_dotenv()

class VisionState(TypedDict):
    workflow: Optional[list[Literal["capture_image", "capture_screen", "analyze_scene", "face_check"]]]
    query: Optional[str]
    result: Optional[str]
    image_path: Optional[str]

def generate_commands(state: VisionState):
    query = state['query']
    
    prompt = f"""
    You are a vision control agent.
    Your task is to convert the user's query into a sequence of vision-related commands.
    
    Available commands:
    - capture_image: Capture an image from the webcam (Use this for "me", "person", "real world").
    - capture_screen: Capture a screenshot of the computer screen (Use this for "screen", "monitor", "this code", "this page").
    - analyze_scene: Analyze the captured image (or screenshot) using a Vision AI.
    - face_check: Detect faces in the captured image.
    - object_detection: List objects found in the image.
    
    User Query: {query}
    
    Output ONLY a JSON list of strings.
    Example: ["capture_screen", "analyze_scene"]
    """
    
    try:
        from groq import Groq
        g_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        try:
            response = g_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
                response_format={"type": "json_object"}
            )
        except Exception as groq_err:
             if "rate_limit" in str(groq_err).lower():
                 response = g_client.chat.completions.create(
                    messages=[{"role": "user", "content": prompt}],
                    model="llama3-8b-8192"
                    # No response_format here
                )
             else:
                 raise groq_err
        content_resp = response.choices[0].message.content.strip()
        data = json.loads(content_resp)
        workflow = data.get("workflow") or data.get("commands") or []
        # If the LLM returned a list directly or in a different key
        if not workflow and isinstance(data, list):
             workflow = data
        elif not workflow:
             # Fallback: extract any list from the dict
             for v in data.values():
                 if isinstance(v, list):
                     workflow = v
                     break
        
    except Exception as e:
        print(f"Vision command generation error: {e}")
        if "screen" in query.lower() or "monitor" in query.lower() or "page" in query.lower():
            workflow = ["capture_screen", "analyze_scene"]
        else:
            workflow = ["capture_image", "analyze_scene"]
        
    return {"workflow": workflow}


def router(state: VisionState) -> Command[Literal["capture_image", "capture_screen", "analyze_scene", "face_check", "object_detection", "__end__"]]:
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
            path = "backend/data/temp_vision.jpg"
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
            path = "backend/data/temp_vision.jpg"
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
            
        client = ChatGroq(model="meta-llama/llama-4-maverick-17b-128e-instruct", api_key=os.getenv("GROQ_API_KEY"))
        
        msg = [
            {
                "role": "user", 
                "content": [
                    {"type": "text", "text": f"Context: User is asking: '{state.get('query')}'. Based on this image, please provide a helpful answer."},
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
            model="meta-llama/llama-4-maverick-17b-128e-instruct",
        )
        
        description = chat_completion.choices[0].message.content
        return {"result": f"I see: {description}"}
        
    except Exception as e:
        return {"result": f"Error analyzing image: {e}"}

def object_detection(state: VisionState):
    image_path = state.get("image_path")
    if not image_path or not os.path.exists(image_path):
        return {"result": "No image for object detection."}
        
    print("Performing object detection...")
    try:
        with open(image_path, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
            
        from groq import Groq
        g_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        
        msg = [
            {
                "role": "user", 
                "content": [
                    {"type": "text", "text": "List all physical objects you see in this image. Be concise."},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{encoded_string}"
                        }
                    }
                ]
            }
        ]
        
        chat_completion = g_client.chat.completions.create(
            messages=msg,
            model="meta-llama/llama-4-maverick-17b-128e-instruct",
        )
        
        objects = chat_completion.choices[0].message.content
        return {"result": f"Objects detected: {objects}"}
    except Exception as e:
        return {"result": f"Error in object detection: {e}"}

def face_check(state: VisionState):
    image_path = state.get("image_path")
    if not image_path or not os.path.exists(image_path):
        return {"result": "No image for face check."}
        
    print("Checking for faces...")
    try:
        # Load the cascade classifier
        # We try to find the standard haarcascade file
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        face_cascade = cv2.CascadeClassifier(cascade_path)
        
        img = cv2.imread(image_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        count = len(faces)
        
        if count > 0:
            return {"result": f"Face check: Success. Detected {count} face(s)."}
        else:
            return {"result": "Face check: No faces detected."}
    except Exception as e:
        return {"result": f"Error in face check: {e}"}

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
    graph.add_node("object_detection", object_detection)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    graph.add_edge("capture_image", "review")
    graph.add_edge("capture_screen", "review")
    graph.add_edge("analyze_scene", "review")
    graph.add_edge("face_check", "review")
    graph.add_edge("object_detection", "review")
    
    graph.add_edge("review", END)
    
    return graph.compile()

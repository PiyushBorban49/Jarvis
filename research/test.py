import cv2
import mediapipe as mp
import pyautogui
import math
import time
import os
import ctypes
import numpy as np
import urllib.request
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

# PyAutoGUI settings
pyautogui.FAILSAFE = False
screen_w, screen_h = pyautogui.size()

# Models setup
models_dir = os.path.join(os.path.dirname(__file__), "models")
os.makedirs(models_dir, exist_ok=True)
hand_model_path = os.path.join(models_dir, "hand_landmarker.task")
face_model_path = os.path.join(models_dir, "face_landmarker.task")

def download_model(url, path):
    if not os.path.exists(path):
        print(f"Downloading model to {path}...")
        urllib.request.urlretrieve(url, path)

# Helper functions
def get_distance(p1, p2):
    return math.hypot(p2.x - p1.x, p2.y - p1.y)

def playpause():
    print("Toggling Media (Play/Pause)...")
    pyautogui.press('playpause')

# State variables
last_scroll_y = 0
is_dragging = False
media_paused = False
last_face_time = time.time()
is_locked = False
head_history = []
swipe_start_x = None
swipe_start_time = 0

def main():
    global last_scroll_y, is_dragging, media_paused, last_face_time, is_locked, head_history, swipe_start_x, swipe_start_time
    
    # Download models if missing
    download_model("https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task", hand_model_path)
    download_model("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task", face_model_path)
    print("Models ready.")

    # Initialize detectors
    hand_options = vision.HandLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=hand_model_path),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1)
    face_options = vision.FaceLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=face_model_path),
        output_face_blendshapes=False,
        output_facial_transformation_matrixes=False,
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1)
        
    hand_detector = vision.HandLandmarker.create_from_options(hand_options)
    face_detector = vision.FaceLandmarker.create_from_options(face_options)
    
    cap = cv2.VideoCapture(0)
    print("Jarvis Vision Core (Tasks API) Initialized. Press 'q' to quit.")
    
    while cap.isOpened():
        success, image = cap.read()
        if not success: continue

        image = cv2.flip(image, 1)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
        timestamp_ms = int(time.time() * 1000)
        
        # Async tasks processing in modern API
        hand_result = hand_detector.detect_for_video(mp_image, timestamp_ms)
        face_result = face_detector.detect_for_video(mp_image, timestamp_ms)
        
        current_time = time.time()
        
        # --- 1. Face & Attention ---
        if face_result and face_result.face_landmarks:
            last_face_time = current_time
            is_locked = False
            face = face_result.face_landmarks[0]
            
            # Simple pose using indices: 1 (nose), 234 (left), 454 (right), 10 (top), 152 (bottom)
            nose = face[1]
            left = face[234]
            right = face[454]
            top = face[10]
            bottom = face[152]
            
            face_width = right.x - left.x
            face_height = bottom.y - top.y
            yaw = (nose.x - left.x) / face_width if face_width > 0 else 0.5
            pitch = (nose.y - top.y) / face_height if face_height > 0 else 0.5
            
            # Draw tiny circle on nose
            cv2.circle(image, (int(nose.x * image.shape[1]), int(nose.y * image.shape[0])), 5, (0, 255, 0), -1)
            
            if yaw < 0.35 or yaw > 0.65:
                if not media_paused:
                    print("User looking away. Pausing Media.")
                    playpause()
                    media_paused = True
            else:
                if media_paused:
                    print("User looking back. Resuming Media.")
                    playpause()
                    media_paused = False
                    
            head_history.append((yaw, pitch, current_time))
            head_history = [h for h in head_history if current_time - h[2] < 1.5]
            
            if len(head_history) > 10:
                yaws = [h[0] for h in head_history]
                pitches = [h[1] for h in head_history]
                yr, pr = max(yaws) - min(yaws), max(pitches) - min(pitches)
                if yr > 0.15 and pr < 0.05:
                    print("HEAD SHAKE DETECTED! (NO)")
                    head_history.clear()
                elif pr > 0.15 and yr < 0.05:
                    print("HEAD NOD DETECTED! (YES)")
                    head_history.clear()
        else:
            if current_time - last_face_time > 10 and not is_locked:
                print("User absent. Auto-Locking...")
                is_locked = True
                
        # --- 2. Hand Gestures ---
        if hand_result and hand_result.hand_landmarks:
            hand = hand_result.hand_landmarks[0]
            
            for lm in hand:
                cv2.circle(image, (int(lm.x * image.shape[1]), int(lm.y * image.shape[0])), 4, (255, 0, 0), -1)
                
            thumb, index, middle, ring, pinky = hand[4], hand[8], hand[12], hand[16], hand[20]
            index_pip, middle_pip, ring_pip, pinky_pip = hand[6], hand[10], hand[14], hand[18]
            wrist = hand[0]
            
            index_up = index.y < index_pip.y
            middle_up = middle.y < middle_pip.y
            ring_up = ring.y < ring_pip.y
            pinky_up = pinky.y < pinky_pip.y
            
            # Move cursor
            if index_up and not middle_up and not ring_up and not pinky_up:
                pyautogui.moveTo(int(index.x * screen_w), int(index.y * screen_h), duration=0.1)
                
            # Pinch to click
            if get_distance(thumb, index) < 0.04:
                if not is_dragging:
                    print("Pinch detected - Mouse Down")
                    pyautogui.mouseDown()
                    is_dragging = True
            else:
                if is_dragging:
                    print("Pinch released - Mouse Up")
                    pyautogui.mouseUp()
                    is_dragging = False
                    
            # Scroll
            if index_up and middle_up and not ring_up and not pinky_up:
                current_y = (index.y + middle.y) / 2
                if last_scroll_y != 0:
                    diff = current_y - last_scroll_y
                    if abs(diff) > 0.02:
                        pyautogui.scroll(int(diff * -1000))
                last_scroll_y = current_y
            else:
                last_scroll_y = 0
                
            # Swipe
            if not index_up and not middle_up and not ring_up and not pinky_up:
                if swipe_start_x is None:
                    swipe_start_x, swipe_start_time = wrist.x, current_time
                else:
                    dx, dt = wrist.x - swipe_start_x, current_time - swipe_start_time
                    if 0 < dt < 1.0:
                        if dx/dt > 1.5:
                            print("Swipe Right! Next Desktop")
                            pyautogui.hotkey('win', 'ctrl', 'right')
                            swipe_start_x = None
                        elif dx/dt < -1.5:
                            print("Swipe Left! Prev Desktop")
                            pyautogui.hotkey('win', 'ctrl', 'left')
                            swipe_start_x = None
            else:
                swipe_start_x = None
                
            # Palm push mute
            if index_up and middle_up and ring_up and pinky_up:
                if get_distance(wrist, middle) > 0.4:
                    print("Open Palm Push! Muting...")
                    pyautogui.press('volumemute')
                    time.sleep(1)

        cv2.imshow('Jarvis Tasks API Vision', image)
        if cv2.waitKey(5) & 0xFF == ord('q'): break
            
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

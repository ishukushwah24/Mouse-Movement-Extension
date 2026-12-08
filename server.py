# Mouse Movement Extension: Flask backend, webcam tracking and OS mouse control.
# OpenCV captures frames; MediaPipe detects landmarks; PyAutoGUI sends mouse events.
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import pyautogui
import math
import time
from flask import Flask, render_template, Response, request, jsonify

app = Flask(__name__)

# Configuration & State
# Disable PyAutoGUI delay for responsiveness
pyautogui.PAUSE = 0  
# Existing configuration disables the corner-based emergency stop.
# Use the dashboard STOP ENGINE button or Ctrl+C in the terminal to stop the server.
pyautogui.FAILSAFE = False 
screen_w, screen_h = pyautogui.size()

engine_state = {
    "online": False,
    "mode": "hand", # Default to hand mode for easier testing
    "smoothing": 12
}

# Previous cursor coordinates used by the smoothing calculation.
plocX, plocY = 0, 0  

# Thresholds to prevent drag jitter
# Fingers must get VERY close to start a click
PINCH_ON = 0.03   
# Fingers must move significantly apart to release the click
PINCH_OFF = 0.05  

# Iris blink threshold
blink_threshold = 0.006  
last_blink_time = 0

# State Machine Variables
left_mouse_down = False
right_mouse_down = False

# Model initialization: load the local .task files once per server process.
# Face landmarks support iris/blink tracking; hand landmarks support gestures.
face_base = python.BaseOptions(model_asset_path='face_landmarker.task')
face_options = vision.FaceLandmarkerOptions(base_options=face_base, output_face_blendshapes=True, num_faces=1)
face_detector = vision.FaceLandmarker.create_from_options(face_options)                             

hand_base = python.BaseOptions(model_asset_path='hand_landmarker.task')
hand_options = vision.HandLandmarkerOptions(base_options=hand_base, num_hands=1)
hand_detector = vision.HandLandmarker.create_from_options(hand_options)

# Video processing and engine logic
def process_frame():
    global plocX, plocY, left_mouse_down, right_mouse_down, last_blink_time
    
    # Open the default webcam using the Windows DirectShow backend.
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    
    # Force 640x480 resolution to limit CPU load
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    while engine_state["online"]:
        success, frame = cap.read()
        if not success: break

        # Mirror the preview so movement feels like looking into a mirror.
        frame = cv2.flip(frame, 1)
        cam_h, cam_w, _ = frame.shape
        
        # MediaPipe expects RGB input, while OpenCV provides BGR frames.
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        
        # Iris tracking mode
        if engine_state["mode"] == "iris":
            margin_x, margin_y = int(cam_w * 0.35), int(cam_h * 0.3) 
            cv2.rectangle(frame, (margin_x, margin_y), (cam_w - margin_x, cam_h - margin_y), (0, 255, 255), 2)

            result = face_detector.detect(mp_image)
            if result.face_landmarks:
                landmarks = result.face_landmarks[0]
                
                # Map the iris landmark from the tracking rectangle to desktop pixels.
                iris = landmarks[473]
                target_x = (iris.x * cam_w - margin_x) / (cam_w - 2 * margin_x) * screen_w
                target_y = (iris.y * cam_h - margin_y) / (cam_h - 2 * margin_y) * screen_h
                
                # Clamp the target to the screen bounds before smoothing.
                target_x = max(0, min(target_x, screen_w))
                target_y = max(0, min(target_y, screen_h))

                # Move a fraction of the remaining distance each frame.
                # A larger smoothing factor reduces jitter but increases lag.
                clocX = plocX + (target_x - plocX) / engine_state["smoothing"]
                clocY = plocY + (target_y - plocY) / engine_state["smoothing"]
                pyautogui.moveTo(clocX, clocY)
                plocX, plocY = clocX, clocY

                # Left click when user blinks
                # Euclidean distance between eyelid landmarks estimates eye closure.
                top_eyelid, bottom_eyelid = landmarks[159], landmarks[145]
                blink_dist = math.hypot(top_eyelid.x - bottom_eyelid.x, top_eyelid.y - bottom_eyelid.y)

                if blink_dist < blink_threshold:
                    if time.time() - last_blink_time > 1.0: # 1 second cooldown to prevent double clicks
                        pyautogui.click()
                        last_blink_time = time.time()
                        cv2.rectangle(frame, (0,0), (cam_w, cam_h), (0, 0, 255), 10) 

        # Hand tracking mode
        elif engine_state["mode"] == "hand":
            margin_x, margin_y = int(cam_w * 0.2), int(cam_h * 0.2)
            cv2.rectangle(frame, (margin_x, margin_y), (cam_w - margin_x, cam_h - margin_y), (255, 0, 255), 2)

            result = hand_detector.detect(mp_image)
            if result.hand_landmarks:
                landmarks = result.hand_landmarks[0]
                # MediaPipe IDs: 8 = index tip, 4 = thumb tip, 12 = middle tip.
                index_tip, thumb_tip, middle_tip = landmarks[8], landmarks[4], landmarks[12]
                
                target_x = (index_tip.x * cam_w - margin_x) / (cam_w - 2 * margin_x) * screen_w
                target_y = (index_tip.y * cam_h - margin_y) / (cam_h - 2 * margin_y) * screen_h
                
                target_x = max(0, min(target_x, screen_w))
                target_y = max(0, min(target_y, screen_h))

                clocX = plocX + (target_x - plocX) / engine_state["smoothing"]
                clocY = plocY + (target_y - plocY) / engine_state["smoothing"]
                pyautogui.moveTo(clocX, clocY)
                plocX, plocY = clocX, clocY
                
                cv2.circle(frame, (int(index_tip.x * cam_w), int(index_tip.y * cam_h)), 5, (255, 0, 0), -1)

                # Drag logic (Index + Thumb): separate press/release thresholds
                # provide hysteresis, reducing repeated events near the boundary.
                left_dist = math.hypot(index_tip.x - thumb_tip.x, index_tip.y - thumb_tip.y)
                
                # Turn ON when fingers touch
                if left_dist < PINCH_ON and not left_mouse_down:
                    pyautogui.mouseDown(button='left')
                    left_mouse_down = True
                
                # Turn OFF only when fingers move significantly apart
                elif left_dist > PINCH_OFF and left_mouse_down:
                    pyautogui.mouseUp(button='left')
                    left_mouse_down = False

                if left_mouse_down:
                    cv2.putText(frame, "LEFT DRAGGING", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

                # Right click logic (Middle + Thumb)
                right_dist = math.hypot(middle_tip.x - thumb_tip.x, middle_tip.y - thumb_tip.y)

                if right_dist < PINCH_ON and not right_mouse_down:
                    pyautogui.mouseDown(button='right')
                    right_mouse_down = True
                elif right_dist > PINCH_OFF and right_mouse_down:
                    pyautogui.mouseUp(button='right')
                    right_mouse_down = False
                    
                if right_mouse_down:
                    cv2.putText(frame, "RIGHT CLICK HOLD", (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        # Encode each annotated frame as JPEG and yield an MJPEG stream part.
        # The browser displays successive frames through an image element.
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        
    if cap:
        cap.release()

# Flask API routes
# Render the dashboard HTML using Flask templates.
@app.route('/')
def index():
    return render_template('index.html')

# Stream webcam frames while the tracking engine is online.
@app.route('/video_feed')
def video_feed():
    return Response(process_frame(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/toggle_engine', methods=['POST'])
def toggle_engine():
    # Reset mouse states just in case the user stops the engine while dragging
    global left_mouse_down, right_mouse_down
    if left_mouse_down: pyautogui.mouseUp(button='left')
    if right_mouse_down: pyautogui.mouseUp(button='right')
    left_mouse_down, right_mouse_down = False, False

    engine_state["online"] = not engine_state["online"]
    return jsonify({"status": "online" if engine_state["online"] else "offline"})

# Accept mode and smoothing changes from the dashboard as JSON.
@app.route('/update_settings', methods=['POST'])
def update_settings():
    data = request.json
    if "mode" in data: engine_state["mode"] = data["mode"]
    if "smoothing" in data: engine_state["smoothing"] = int(data["smoothing"])
    return jsonify({"success": True})

# Start the local development server on Flask's default port (5000).
if __name__ == '__main__':
    app.run(debug=True, threaded=True)
# Mouse Movement Extension

## 1. Project overview
A local Flask web application that controls the computer mouse through webcam-based hand gestures or iris tracking. The objective is to demonstrate an alternative to conventional mouse input using computer vision. No external tracking hardware is required for these two modes.

## 2. Features and controls
| Mode | Action | Result |
|---|---|---|
| Hand | Move index fingertip | Move cursor |
| Hand | Pinch thumb and index finger | Hold left button; release to click or finish dragging |
| Hand | Pinch thumb and middle finger | Hold right button; release to finish the action |
| Iris | Move tracked iris | Move cursor |
| Iris | Blink | Left click, subject to a one-second cooldown |

The dashboard has a webcam preview, engine start/stop button, status indicator and smoothing slider (1–25). Neural BCI is a work-in-progress UI option only; no neural input is implemented.

## 3. Technologies
| Technology | Role |
|---|---|
| Python | Backend programming |
| Flask | HTML serving, JSON endpoints and video streaming |
| OpenCV | Webcam capture, image conversion and annotations |
| MediaPipe Tasks | Face and hand landmark detection |
| PyAutoGUI | Desktop cursor movement and mouse button events |
| HTML, CSS, JavaScript | Dashboard, styling and server communication |

## 4. Project structure
```text
mouse-movement-extension-main/
├── server.py                 # Tracking engine and Flask routes
├── face_landmarker.task      # Face landmark model
├── hand_landmarker.task      # Hand landmark model
├── templates/index.html     # Dashboard markup
├── static/css/style.css     # Dashboard styling
├── static/js/app.js         # UI and API communication
├── related documents/        # Existing project reference materials
├── PROJECT_EXPLANATION.md    # Detailed implementation notes
├── README.md
└── .gitignore
```

## 5. Windows setup
Requirements: Python 3.11 (3.11.9 used in the supplied installation log), a webcam and a desktop session. Extract the ZIP and open PowerShell inside the folder containing `server.py`.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install opencv-python mediapipe pyautogui Flask
python server.py
```
Open http://127.0.0.1:5000/ in a browser on the same computer. Keep the terminal running. These are the existing project dependencies; this documentation update does not pin or change versions.

## 6. How to use
1. Explicitly select Hand Gestures or Iris Tracking. The original backend initially uses hand mode, although the HTML initially shows iris selected; switch modes if necessary to synchronize them.
2. Set smoothing to 12 as a starting point.
3. Click START ENGINE and keep your hand or face visible to the webcam.
4. Use the controls listed above and adjust smoothing as needed.
5. Click STOP ENGINE before closing the page. Stop Flask with Ctrl+C in PowerShell when finished.

## 7. Working principle
```text
Webcam → OpenCV → MediaPipe landmarks → Coordinate mapping
       → Smoothing / gesture detection → PyAutoGUI → Desktop mouse
       → Annotated JPEG frames → Flask video stream → Dashboard
```
See [PROJECT_EXPLANATION.md](PROJECT_EXPLANATION.md) for the algorithm, API routes, limitations and suggested tests.

## 8. Important limitations
The webcam uses the Windows DirectShow backend. Lighting, camera position and landmark visibility affect tracking. PyAutoGUI's built-in corner failsafe is disabled in the original code; keep the stop control and terminal accessible. Flask debug mode is for local development only. No live camera or mouse test was performed as part of this documentation revision.

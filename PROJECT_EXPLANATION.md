# Technical explanation — Mouse Movement Extension

## Objective and architecture
The project demonstrates hands-free or gesture-based mouse interaction. The browser provides controls and a preview; Python performs computer vision and controls the mouse on the computer running Flask. The browser does not perform the landmark inference itself.

## File-by-file explanation
- `server.py`: initializes Flask, screen size, engine state and landmark detectors. `process_frame()` captures and processes webcam images, performs cursor actions, and yields annotated JPEG images.
- `templates/index.html`: declares the dashboard, status indicator, video element, tracking-mode radio buttons, smoothing slider and start/stop button.
- `static/css/style.css`: defines the dark theme, translucent panel, status animations, control styling and responsive single-column layout below 900 px.
- `static/js/app.js`: caches DOM elements, sends JSON POST requests using `fetch()`, updates labels and starts or stops the MJPEG preview.
- `face_landmarker.task` and `hand_landmarker.task`: local MediaPipe model assets loaded at server initialization.

## Algorithm
1. Open webcam index 0 with DirectShow and request 640 × 480 resolution.
2. Mirror each frame, convert BGR to RGB and create a MediaPipe image.
3. Run either the face or hand detector depending on the engine mode.
4. Map normalized landmark coordinates to screen pixels using the active camera rectangle. For each axis, the mapping is `(landmark * camera_size - margin) / (camera_size - 2 * margin) * screen_size`. Clamp to the screen bounds.
5. Smooth the cursor using `new = previous + (target - previous) / smoothing`. A factor of 1 uses the target directly; larger factors respond more gradually.
6. Apply mouse events with PyAutoGUI, annotate the frame, encode it as JPEG and stream it to the dashboard.

### Hand mode
The tracking rectangle uses 20% margins on both axes. Landmark 8 (index fingertip) controls position. Landmark 4 (thumb) and landmark 12 (middle fingertip) support pinches. The Euclidean distance in normalized x/y coordinates is calculated for each pinch. A distance below 0.03 presses the corresponding button; a distance above 0.05 releases it. The two thresholds reduce jitter (hysteresis). Boolean flags remember whether each mouse button is held. Movement during a hold produces dragging.

### Iris mode
The tracking rectangle uses 35% horizontal and 30% vertical margins. Face landmark 473 supplies cursor position. Landmarks 159 and 145 represent eyelid points used to estimate eye closure. A distance below 0.006 triggers a left click when more than one second has elapsed since the last click. These are fixed thresholds in the original code, not calibrated accuracy measurements.

## Flask endpoints
| Method | Endpoint | Behavior |
|---|---|---|
| GET | `/` | Render dashboard |
| GET | `/video_feed` | Stream multipart JPEG images |
| POST | `/toggle_engine` | Release held buttons, toggle engine, return status |
| POST | `/update_settings` | Update mode and/or integer smoothing value from JSON |

## Suggested manual testing (not executed)
| Test | Expected result |
|---|---|
| Open local URL | Dashboard loads |
| Start engine | Online indicator and webcam preview appear |
| Select hand mode and move index fingertip | Desktop cursor follows |
| Pinch and release each finger pair | Corresponding mouse button presses and releases |
| Select iris mode and blink | Click subject to cooldown |
| Increase smoothing | Cursor responds more gradually |
| Stop engine while dragging | Held buttons are released and preview stops |

## Existing limitations and implementation notes
- Tracking requires visible landmarks; loss of a hand does not explicitly release held mouse buttons in the processing loop. The toggle endpoint does release them.
- Initial backend mode and HTML radio selection differ. Explicitly select the desired mode.
- Neural BCI has no processing branch; the UI option is styled as unavailable but is not actually disabled by an HTML attribute.
- The original code uses fixed thresholds, does not validate all incoming settings, and disables the PyAutoGUI corner failsafe.
- Debug mode may initialize models twice because of Flask's reloader. This is a local development setup, not a production deployment.
- No accuracy, latency or usability results are claimed. Manual testing on the target computer is still required.

## Conclusion
The implementation integrates webcam capture, landmark detection, coordinate mapping, smoothing, mouse event generation and a local web dashboard. This revision adds documentation and source comments only; the original feature set and executable logic are retained.

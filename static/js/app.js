// Dashboard controller: connect HTML controls to Flask JSON endpoints.
// DOM Elements: cache references to controls, status text and video elements.
const smoothSlider = document.getElementById('smoothing');
const smoothValDisplay = document.getElementById('smooth-val');
const startBtn = document.getElementById('start-engine-btn');
const statusText = document.getElementById('connection-status');
const pulseDot = document.getElementById('pulse-dot');

const modeRadios = document.querySelectorAll('input[name="tracking-mode"]');
const videoStream = document.getElementById('video-stream');
const videoPlaceholder = document.getElementById('video-placeholder');

// Network wrapper: send JSON via POST and return the parsed server response.
// Report network or HTTP errors to the browser console.
async function sendPayload(endpoint, payload) {
    try {
        const response = await fetch(`/${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
        return await response.json();
    } catch (error) {
        console.error("Connection failed:", error);
        return { error: true, message: error.message };
    }
}

// Update the displayed slider value immediately as the slider moves.
smoothSlider.addEventListener('input', (e) => {
    smoothValDisplay.textContent = e.target.value;
});

// Send the selected smoothing value when the slider change is committed.
smoothSlider.addEventListener('change', (e) => {
    sendPayload('update_settings', { smoothing: e.target.value });
});

// Notify the backend whenever a tracking mode is selected.
modeRadios.forEach(radio => {
    radio.addEventListener('change', (e) => {
        sendPayload('update_settings', { mode: e.target.value });
    });
});

// Toggle engine state, then update the dashboard and webcam stream
// according to the backend response.
startBtn.addEventListener('click', async () => {
    // Prevent spam clicking while waiting for server
    startBtn.disabled = true;
    startBtn.style.opacity = '0.5';

    const response = await sendPayload('toggle_engine', {});
    
    if (!response.error && response.status === "online") {
        // UI: ONLINE STATE
        pulseDot.classList.add('active');
        statusText.textContent = "SYSTEM ONLINE";
        statusText.style.color = "var(--success)";
        
        startBtn.textContent = "STOP ENGINE";
        startBtn.className = "cyber-btn danger";
        
        // Start video stream
        videoPlaceholder.style.display = "none";
        videoStream.style.display = "block";
        // Force reload of the stream by appending a timestamp
        videoStream.src = `/video_feed?t=${new Date().getTime()}`;

    } else {
        // UI: OFFLINE STATE
        pulseDot.classList.remove('active');
        statusText.textContent = "SYSTEM OFFLINE";
        statusText.style.color = "var(--text-main)";
        
        startBtn.textContent = "START ENGINE";
        startBtn.className = "cyber-btn primary";
        
        // Stop video stream
        videoStream.src = "";
        videoStream.style.display = "none";
        videoPlaceholder.style.display = "flex";
    }

    startBtn.disabled = false;
    startBtn.style.opacity = '1';
});
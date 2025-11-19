from flask import Flask, Response
import cv2
import threading
import time

app = Flask(__name__)

# === Camera Setup ===
camera = cv2.VideoCapture(0)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
camera.set(cv2.CAP_PROP_FPS, 30)

latest_frame = None

def capture_frames():
    global latest_frame
    while True:
        success, frame = camera.read()
        if success:
            _, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
            latest_frame = buffer.tobytes()
        else:
            time.sleep(0.05)

threading.Thread(target=capture_frames, daemon=True).start()

def generate_frames():
    global latest_frame
    while True:
        if latest_frame is not None:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + latest_frame + b'\r\n')
        time.sleep(0.05)

# === Flask Routes ===
@app.route('/video')
def video():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/')
def index():
    return """
    <html>
    <head>
        <title>ROSMASTER Camera Dashboard</title>
        <style>
            body {
                font-family: 'Segoe UI', Arial, sans-serif;
                background-color: #121212;
                color: white;
                margin: 0;
                padding: 0;
                display: flex;
                flex-direction: column;
                justify-content: center;
                align-items: center;
                height: 100vh;
            }
            h1 {
                margin-bottom: 20px;
                color: #00bcd4;
                font-size: 2em;
            }
            .camera-container {
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                background-color: #1e1e1e;
                padding: 20px;
                border-radius: 20px;
                box-shadow: 0 0 15px rgba(0, 0, 0, 0.5);
            }
            #camera {
                border-radius: 10px;
                border: 4px solid #333;
            }
            #status {
                margin-top: 15px;
                padding: 12px 25px;
                border-radius: 20px;
                font-size: 1.1em;
                font-weight: bold;
                min-width: 280px;
                text-align: center;
            }
            .normal {
                background-color: #4CAF50;
                color: white;
            }
            .warning {
                background-color: #FFC107;
                color: black;
            }
            .hidden {
                display: none;
            }
            #time {
                margin-top: 10px;
                font-size: 0.9em;
                color: #bbb;
            }
        </style>
    </head>
    <body>
        <h1>ROSMASTER Camera Dashboard</h1>
        <div class="camera-container">
            <img id="camera" src="/video" width="320" height="240">
            <div id="status" class="hidden">Initializing...</div>
            <div id="time"></div>
        </div>

        <script>
            const statusBox = document.getElementById('status');
            const timeBox = document.getElementById('time');

            function setStatus(message, type) {
                if (message === "") {
                    statusBox.className = "hidden";
                    statusBox.textContent = "";
                } else {
                    statusBox.className = type;
                    statusBox.textContent = message;
                }
                const now = new Date();
                timeBox.textContent = "Last updated: " + now.toLocaleTimeString();
            }

            // === Schedule Settings ===
            const schedule = [
                { start: 0, end: 25, message: "", type: "" },
                { start: 25, end: 40, message: "Pressure ~20 hPa - Normal", type: "normal" },
                { start: 40, end: 80, message: "", type: "" },
                { start: 80, end: 97, message: "Liquid Pressure High - Warning", type: "warning" },
                { start: 97, end: 130, message: "", type: "" },
                { start: 130, end: 150, message: "Valve is Closed - Normal", type: "normal" },
                { start: 150, end: 172, message: "", type: "" },
                { start: 172, end: 220, message: "Obstacle Detected - Warning", type: "warning" },
            ];

            const startTime = Date.now();

            function updateStatus() {
                const elapsed = (Date.now() - startTime) / 1000;
                for (const item of schedule) {
                    if (elapsed >= item.start && elapsed < item.end) {
                        setStatus(item.message, item.type);
                        return;
                    }
                }
                setStatus("", ""); // after last event, hide
            }

            setInterval(updateStatus, 1000);
        </script>
    </body>
    </html>
    """


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, threaded=True)

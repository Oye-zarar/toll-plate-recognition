import cv2
import sqlite3
import easyocr
from flask import Flask, render_template, Response
from ultralytics import YOLO
from datetime import datetime, timedelta

app = Flask(__name__)

# --- ADD THIS FUNCTION ---
def init_db():
    conn = sqlite3.connect("toll_system.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS toll_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_number TEXT NOT NULL,
            timestamp DATETIME,
            image_path TEXT,
            is_blacklisted INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

# --- CALL IT HERE ---
init_db()
# --- Load Models ---
model = YOLO("best.pt")
reader = easyocr.Reader(['en'])
DB_NAME = "toll_system.db"

def log_to_db(plate_text):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # 60-second duplicate check
    one_min_ago = (datetime.now() - timedelta(seconds=60)).strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute("SELECT * FROM toll_logs WHERE plate_number = ? AND timestamp > ?", (plate_text, one_min_ago))
    
    if not cursor.fetchone():
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        # Check if blacklisted (You can expand this list)
        is_stolen = 1 if plate_text in ["ABC1234", "XYZ789"] else 0
        cursor.execute("INSERT INTO toll_logs (plate_number, timestamp, is_blacklisted) VALUES (?, ?, ?)", 
                       (plate_text, now, is_stolen))
        conn.commit()
    conn.close()

def gen_frames():
    cap = cv2.VideoCapture(0)
    while True:
        success, frame = cap.read()
        if not success: break
        
        results = model(frame, stream=True)
        for r in results:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                # Draw Box
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
                # OCR Logic
                plate_crop = frame[y1:y2, x1:x2]
                if plate_crop.size > 0:
                    ocr_res = reader.readtext(plate_crop, detail=0)
                    if ocr_res:
                        text = ocr_res[0].upper().replace(" ", "")
                        cv2.putText(frame, text, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0), 2)
                        log_to_db(text) # Save to DB automatically
        
        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route('/')
def index():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM toll_logs ORDER BY timestamp DESC LIMIT 10")
    logs = cursor.fetchall()
    conn.close()
    return render_template('index.html', logs=logs)

@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
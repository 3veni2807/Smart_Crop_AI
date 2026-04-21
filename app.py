from flask import Flask, request, jsonify, send_from_directory
import os, sys, types, numpy as np, joblib, requests as req

app = Flask(__name__, static_folder='static')

# ══════════════════════════════════════════════
#  🔑  PUT YOUR GEMINI API KEY HERE
# ══════════════════════════════════════════════
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY_HERE"
# ══════════════════════════════════════════════

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta"
    f"/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
)

# ── CORS ──────────────────────────────────────
@app.after_request
def add_cors(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    return response

@app.route('/', defaults={'path': ''}, methods=['OPTIONS'])
@app.route('/<path:path>', methods=['OPTIONS'])
def options_handler(path):
    return '', 204

# ── Model ─────────────────────────────────────
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'crop_model.pkl')
MODEL_TXT  = os.path.join(os.path.dirname(__file__), 'crop_model.txt')

CLASSES = [
    'apple','banana','blackgram','chickpea','coconut','coffee',
    'cotton','grapes','jute','kidneybeans','lentil','maize',
    'mango','mothbeans','mungbean','muskmelon','orange','papaya',
    'pigeonpeas','pomegranate','rice','watermelon'
]

booster = None

def load_model():
    global booster
    try:
        import lightgbm as lgb
        if os.path.exists(MODEL_TXT):
            booster = lgb.Booster(model_str=open(MODEL_TXT).read())
            print("✅ Model loaded from crop_model.txt"); return
        if os.path.exists(MODEL_PATH):
            print("📦 Extracting model from pkl...")
            lgbm_pkg=types.ModuleType('lightgbm'); lgbm_pkg.__path__=[]
            lgbm_basic=types.ModuleType('lightgbm.basic')
            lgbm_sklearn=types.ModuleType('lightgbm.sklearn')
            lgbm_compat=types.ModuleType('lightgbm.compat')
            class _FB:
                def __setstate__(self,s): self.__dict__.update(s)
            class _FL:
                def __setstate__(self,s): self.__dict__.update(s)
            lgbm_basic.Booster=_FB; lgbm_sklearn.LGBMClassifier=_FL
            lgbm_pkg.LGBMClassifier=_FL; lgbm_pkg.Booster=_FB
            _saved={k:sys.modules.get(k) for k in ['lightgbm','lightgbm.basic','lightgbm.sklearn','lightgbm.compat']}
            sys.modules.update({'lightgbm':lgbm_pkg,'lightgbm.basic':lgbm_basic,'lightgbm.sklearn':lgbm_sklearn,'lightgbm.compat':lgbm_compat})
            try:
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    fake_obj=joblib.load(MODEL_PATH)
                model_str=fake_obj.__dict__['_Booster'].__dict__['_handle']
                with open(MODEL_TXT,'w') as f: f.write(model_str)
            finally:
                for k,v in _saved.items():
                    if v is None: sys.modules.pop(k,None)
                    else: sys.modules[k]=v
            booster=lgb.Booster(model_str=model_str)
            print(f"✅ Model loaded! {len(CLASSES)} crops ready.")
    except ImportError: print("❌ lightgbm not installed. Run: pip install lightgbm")
    except Exception as e: print(f"❌ Model load failed: {e}")

load_model()

FEATURE_ORDER = ['N','P','K','temperature','humidity','pH','rainfall']

# ── Routes ────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/predict', methods=['POST'])
def predict():
    if booster is None: return jsonify({'error':'Model not loaded'}), 500
    data = request.json
    try:
        features = np.array([[float(data[f]) for f in FEATURE_ORDER]])
        probs = booster.predict(features)[0]
        top_idx = np.argsort(probs)[::-1][:3]
        crop = CLASSES[top_idx[0]]
        confidence = round(float(probs[top_idx[0]])*100, 1)
        top3 = [{'crop':CLASSES[i],'prob':round(float(probs[i])*100,1)} for i in top_idx]
        return jsonify({'crop':crop,'confidence':confidence,'top3':top3})
    except Exception as e: return jsonify({'error':str(e)}), 400

@app.route('/classes')
def classes():
    return jsonify({'classes':CLASSES,'model_loaded':booster is not None})

# ── Weather endpoint ───────────────────────────
# Hardcoded climate data for major Indian locations
CLIMATE_DB = {
    # Format: 'keyword': (temp_C, humidity_%, annual_rainfall_mm, display_name)
    'hyderabad':   (27.0, 62, 812,  'Hyderabad, Telangana'),
    'telangana':   (27.5, 60, 900,  'Telangana'),
    'andhra':      (29.0, 68, 950,  'Andhra Pradesh'),
    'vizag':       (28.5, 74, 1050, 'Visakhapatnam, AP'),
    'warangal':    (28.0, 60, 870,  'Warangal, Telangana'),
    'karimnagar':  (28.5, 58, 850,  'Karimnagar, Telangana'),
    'pune':        (23.5, 65, 722,  'Pune, Maharashtra'),
    'mumbai':      (27.0, 80, 2167, 'Mumbai, Maharashtra'),
    'maharashtra': (25.0, 68, 1200, 'Maharashtra'),
    'delhi':       (24.5, 60, 617,  'Delhi'),
    'punjab':      (21.0, 65, 649,  'Punjab'),
    'haryana':     (22.0, 62, 614,  'Haryana'),
    'up':          (24.0, 66, 870,  'Uttar Pradesh'),
    'lucknow':     (24.5, 67, 896,  'Lucknow, UP'),
    'varanasi':    (25.0, 68, 1000, 'Varanasi, UP'),
    'mp':          (24.0, 62, 1100, 'Madhya Pradesh'),
    'bhopal':      (23.5, 63, 1146, 'Bhopal, MP'),
    'indore':      (23.0, 60, 900,  'Indore, MP'),
    'rajasthan':   (24.0, 42, 313,  'Rajasthan'),
    'jaipur':      (23.5, 44, 650,  'Jaipur, Rajasthan'),
    'jodhpur':     (25.0, 38, 370,  'Jodhpur, Rajasthan'),
    'gujarat':     (26.0, 60, 900,  'Gujarat'),
    'ahmedabad':   (25.5, 57, 782,  'Ahmedabad, Gujarat'),
    'surat':       (27.5, 72, 1200, 'Surat, Gujarat'),
    'karnataka':   (24.0, 68, 1139, 'Karnataka'),
    'bangalore':   (22.5, 65, 971,  'Bengaluru, Karnataka'),
    'bengaluru':   (22.5, 65, 971,  'Bengaluru, Karnataka'),
    'mysore':      (23.5, 64, 787,  'Mysore, Karnataka'),
    'kerala':      (27.0, 82, 3000, 'Kerala'),
    'kochi':       (27.5, 83, 3200, 'Kochi, Kerala'),
    'thiruvananthapuram': (27.8, 80, 1650, 'Thiruvananthapuram, Kerala'),
    'tamilnadu':   (28.5, 72, 925,  'Tamil Nadu'),
    'tamil':       (28.5, 72, 925,  'Tamil Nadu'),
    'chennai':     (28.6, 75, 1400, 'Chennai, Tamil Nadu'),
    'coimbatore':  (25.0, 66, 690,  'Coimbatore, Tamil Nadu'),
    'westbengal':  (26.0, 78, 1600, 'West Bengal'),
    'kolkata':     (26.5, 80, 1582, 'Kolkata, West Bengal'),
    'assam':       (24.0, 82, 2818, 'Assam'),
    'odisha':      (27.0, 76, 1489, 'Odisha'),
    'bihar':       (24.5, 68, 1200, 'Bihar'),
    'patna':       (24.0, 67, 1100, 'Patna, Bihar'),
    'jharkhand':   (23.5, 68, 1200, 'Jharkhand'),
    'chhattisgarh':(24.5, 68, 1370, 'Chhattisgarh'),
    'raipur':      (24.5, 65, 1338, 'Raipur, Chhattisgarh'),
    'himachal':    (14.0, 60, 1469, 'Himachal Pradesh'),
    'shimla':      (12.0, 68, 1575, 'Shimla, Himachal Pradesh'),
    'uttarakhand': (15.0, 65, 1500, 'Uttarakhand'),
    'dehradun':    (18.5, 68, 2073, 'Dehradun, Uttarakhand'),
    'goa':         (26.5, 80, 3000, 'Goa'),
    'nagpur':      (25.5, 60, 1064, 'Nagpur, Maharashtra'),
    'vijaywada':   (29.0, 68, 1100, 'Vijayawada, AP'),
    'vijayawada':  (29.0, 68, 1100, 'Vijayawada, AP'),
    'tirupati':    (28.5, 65, 900,  'Tirupati, AP'),
    'nellore':     (29.5, 70, 1000, 'Nellore, AP'),
    'guntur':      (29.5, 68, 950,  'Guntur, AP'),
    'kurnool':     (28.0, 58, 680,  'Kurnool, AP'),
    'nizamabad':   (28.0, 60, 900,  'Nizamabad, Telangana'),
    'khammam':     (28.5, 62, 950,  'Khammam, Telangana'),
    'nalgonda':    (27.5, 58, 800,  'Nalgonda, Telangana'),
    'medak':       (27.0, 60, 870,  'Medak, Telangana'),
    'adilabad':    (26.5, 60, 1100, 'Adilabad, Telangana'),
    'india':       (25.0, 65, 1083, 'India (average)'),
}

def lookup_climate(location_str):
    loc = location_str.lower().strip()
    # Remove common words
    for word in ['district','city','state','village','mandal','taluk','tehsil']:
        loc = loc.replace(word,'').strip()
    # Direct match
    for key, val in CLIMATE_DB.items():
        if key in loc:
            return val
    # Default to India average
    return (25.0, 65, 1083, location_str + ' (India avg)')

@app.route('/weather', methods=['POST'])
def weather():
    data     = request.json
    location = data.get('location', '').strip()
    if not location:
        return jsonify({'error': 'No location provided'}), 400
    temp, hum, rain, display = lookup_climate(location)
    return jsonify({
        'temperature': temp,
        'humidity':    hum,
        'rainfall':    rain,
        'location':    display,
        'season':      'Annual average',
    })

# ── Chat endpoint ──────────────────────────────
@app.route('/chat', methods=['POST'])
def chat():
    data     = request.json
    history  = data.get('history', [])
    lang_sys = data.get('sys', 'Always respond in English.')
    params   = data.get('params', None)

    prediction = None
    if params and booster is not None:
        try:
            features = np.array([[float(params[f]) for f in FEATURE_ORDER]])
            probs    = booster.predict(features)[0]
            top_idx  = np.argsort(probs)[::-1][:3]
            prediction = {
                'crop': CLASSES[top_idx[0]],
                'confidence': round(float(probs[top_idx[0]])*100, 1),
                'top3': [{'crop':CLASSES[i],'prob':round(float(probs[i])*100,1)} for i in top_idx]
            }
        except Exception as e: print(f"Predict error: {e}")

    system_prompt = lang_sys + """
You are CropAI, a friendly agricultural assistant for Indian farmers.
Your job: help identify the best crop based on soil and climate conditions.

You need to collect 7 values through natural conversation:
1. N (Nitrogen kg/ha) - range 0-200
2. P (Phosphorus kg/ha) - range 0-150
3. K (Potassium kg/ha) - range 0-210
4. Temperature (°C) - ask user to tap 📍 in app to auto-fill from their location
5. Humidity (%) - auto-filled from location
6. pH (soil pH) - range 3.5-9.5
7. Rainfall (mm/year) - auto-filled from location

RULES:
- Ask only for N, P, K, pH from the user. For temperature/humidity/rainfall, tell them to tap the 📍 Location button — it auto-fills from their city.
- Be warm and conversational. Once you have N, P, K, pH, remind them to tap 📍 if they haven't.
- When ALL 7 values are known, output this EXACT trigger on its own line:
  ##PREDICT##{"N":90,"P":42,"K":43,"temperature":20.8,"humidity":82,"pH":6.5,"rainfall":202.9}##
- Then continue naturally.
- When prediction result arrives, explain: why that crop suits the NPK, how climate matches, one practical tip for Indian farmers."""

    gemini_messages = []
    if prediction:
        context = f"""ML model predicted: {prediction['crop']} ({prediction['confidence']}% confidence).
Top 3: {', '.join([f"{t['crop']} ({t['prob']}%)" for t in prediction['top3']])}
Now explain this result warmly and in detail."""
        gemini_messages = [{'role':h['role'],'parts':[{'text':h['content']}]} for h in history[:-1]]
        gemini_messages.append({'role':'user','parts':[{'text':history[-1]['content']+f"\n\n[SYSTEM: {context}]"}]})
    else:
        gemini_messages = [{'role':h['role'],'parts':[{'text':h['content']}]} for h in history]

    if GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
        return jsonify({'error':'Gemini API key not set. Open app.py line 9 and replace YOUR_GEMINI_API_KEY_HERE with your real key.'}), 500

    try:
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": gemini_messages,
            "generationConfig": {"temperature": 0.7, "maxOutputTokens": 600}
        }
        r = req.post(GEMINI_URL, json=payload, timeout=25)
        result = r.json()
        if 'candidates' in result:
            reply = result['candidates'][0]['content']['parts'][0]['text']
            return jsonify({'reply':reply,'prediction':prediction})
        elif 'error' in result:
            return jsonify({'error':result['error'].get('message','Gemini error')}), 400
        else:
            return jsonify({'error':'Unexpected Gemini response'}), 500
    except req.exceptions.Timeout:
        return jsonify({'error':'Request timed out'}), 504
    except Exception as e:
        print(f"Chat error: {e}")
        return jsonify({'error':str(e)}), 500

if __name__ == '__main__':
    import socket
    try:    local_ip = socket.gethostbyname(socket.gethostname())
    except: local_ip = '127.0.0.1'
    print(f"\n{'─'*52}")
    print(f"🌾 CropAI Chatbot Server running!")
    print(f"   Local:   http://localhost:5000")
    print(f"   Network: http://{local_ip}:5000  ← enter this in the app")
    print(f"{'─'*52}\n")
    app.run(host='0.0.0.0', port=5000, debug=False)

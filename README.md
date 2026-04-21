# 🌾 CropAI — Android APK Build Guide

## 📁 What's Inside

```
cropai-apk/
├── app.py                  ← Flask backend (runs on your PC)
├── crop_model.pkl          ← Your LightGBM model
├── requirements.txt        ← Python dependencies
├── capacitor.config.json   ← Capacitor/Android config
├── package.json            ← Node dependencies
└── www/
    └── index.html          ← Mobile app UI
```

---

## 🖥️ PART 1 — Start the Flask Server (your PC)

```bash
# Install Python dependencies
pip install flask lightgbm numpy scikit-learn flask-cors

# Run the server (shows your local IP automatically)
python app.py
```

You'll see something like:
```
🌾 CropAI Server running!
   Network: http://192.168.1.42:5000  ← use this in the app
```

> ⚠️ Keep this terminal open while using the app. Your PC and phone must be on the **same WiFi network**.

---

## 📱 PART 2 — Build the APK

### Prerequisites (install once)
| Tool | Download |
|------|----------|
| Node.js 18+ | https://nodejs.org |
| Android Studio | https://developer.android.com/studio |
| JDK 17 | bundled with Android Studio |

### Step 1 — Install Node dependencies
```bash
cd cropai-apk
npm install
```

### Step 2 — Add Android platform
```bash
npx cap add android
```

### Step 3 — Sync web files to Android
```bash
npx cap sync android
```

### Step 4 — Open in Android Studio
```bash
npx cap open android
```

### Step 5 — Build the APK in Android Studio
1. Wait for Gradle sync to finish
2. Go to **Build → Build Bundle(s) / APK(s) → Build APK(s)**
3. APK will be at:
   ```
   android/app/build/outputs/apk/debug/app-debug.apk
   ```
4. Transfer to your phone and install!

> 💡 On your phone, go to **Settings → Security → Install unknown apps** and allow installation from Files.

---

## 📲 PART 3 — Using the App

1. Open **CropAI** on your phone
2. Tap the **"Set Server IP"** button (top right)
3. Enter your PC's IP:port, e.g. `192.168.1.42:5000`
4. Tap **Ping** — it should turn green ✅
5. Go to **Settings** tab → paste your **Gemini API key**
6. Go to **Predict** tab → fill values → tap **Predict Best Crop**!

---

## 🔑 Gemini API Key (Free)
1. Go to https://aistudio.google.com
2. Sign in with Google
3. Click **"Get API Key"**
4. Paste it in the app's Settings tab

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---------|-----|
| Can't connect to server | Make sure PC & phone are on same WiFi. Check Windows Firewall allows port 5000 |
| `lightgbm` not found | Run `pip install lightgbm` on your PC |
| APK won't install | Enable "Install unknown apps" in Android settings |
| Gradle sync fails | Open Android Studio SDK Manager, install Android 13 (API 33) |
| Blank screen in app | Check `capacitor.config.json` has `"cleartext": true` |

---

## 🌐 Want to go fully online later?
Deploy Flask to **Railway** (free): https://railway.app
Then update the server IP in the app to your Railway URL.

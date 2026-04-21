# How to enable Voice Input + TTS in CropAI

## Step 1 — Copy MainActivity.java
After `npx cap add android`, copy:
```
android-patches/MainActivity.java
  → android/app/src/main/java/com/cropai/advisor/MainActivity.java
```
(Overwrite the existing file)

## Step 2 — Edit AndroidManifest.xml
File: `android/app/src/main/AndroidManifest.xml`

Add inside `<manifest>` tag (before `<application>`):
```xml
<uses-permission android:name="android.permission.RECORD_AUDIO"/>
<uses-permission android:name="android.permission.INTERNET"/>
<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE"/>
```

Add inside `<application>` tag:
```xml
<queries>
    <intent>
        <action android:name="android.speech.RecognitionService"/>
    </intent>
</queries>
```

## Step 3 — Build
```bash
npx cap sync android
npx cap open android
# Build → Build APK(s)
```

## How it works
- Voice input: tapping 🎤 calls `AndroidBridge.startVoiceInput()` which opens
  Android's native speech recognition dialog (Google Speech Services).
  Result comes back via `window.onVoiceResult(text, error)`.

- TTS: tapping "Read aloud" calls `AndroidBridge.speak(text, lang)` which
  uses Android's built-in TextToSpeech engine. Supports en-IN, hi-IN, te-IN.

- Both work WITHOUT any npm packages — pure native Android via JavascriptInterface.

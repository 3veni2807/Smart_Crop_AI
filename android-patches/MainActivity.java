package com.cropai.advisor;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.speech.RecognizerIntent;
import android.speech.tts.TextToSpeech;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.webkit.JavascriptInterface;

import androidx.annotation.NonNull;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import com.getcapacitor.BridgeActivity;

import java.util.ArrayList;
import java.util.Locale;

public class MainActivity extends BridgeActivity {

    private static final int MIC_PERMISSION_CODE = 1001;
    private static final int SPEECH_REQUEST_CODE = 2001;
    private TextToSpeech tts;
    private boolean ttsReady = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // ── 1. Init Android TTS ──────────────────────────
        tts = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                ttsReady = true;
            }
        });

        // ── 2. Request mic permission ────────────────────
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this,
                new String[]{Manifest.permission.RECORD_AUDIO}, MIC_PERMISSION_CODE);
        }

        // ── 3. Override WebView to grant mic to Web Speech API ──
        WebView webView = getBridge().getWebView();
        webView.getSettings().setJavaScriptEnabled(true);

        // Inject JavaScript bridge for native TTS and STT
        webView.addJavascriptInterface(new NativeBridge(), "AndroidBridge");

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(PermissionRequest request) {
                // Grant mic permission to WebView for Web Speech API
                runOnUiThread(() -> request.grant(request.getResources()));
            }
        });
    }

    // ── Native Bridge exposed to JavaScript ─────────────
    private class NativeBridge {

        @JavascriptInterface
        public void speak(String text, String langCode) {
            if (!ttsReady) return;
            Locale locale;
            if (langCode.startsWith("hi")) locale = new Locale("hi", "IN");
            else if (langCode.startsWith("te")) locale = new Locale("te", "IN");
            else locale = new Locale("en", "IN");

            tts.setLanguage(locale);
            tts.setSpeechRate(0.9f);
            tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "cropai_tts");
        }

        @JavascriptInterface
        public void stopSpeaking() {
            if (ttsReady) tts.stop();
        }

        @JavascriptInterface
        public void startVoiceInput(String langCode) {
            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, langCode);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, langCode);
            intent.putExtra(RecognizerIntent.EXTRA_ONLY_RETURN_LANGUAGE_PREFERENCE, langCode);
            intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Speak now...");
            intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
            try {
                startActivityForResult(intent, SPEECH_REQUEST_CODE);
            } catch (Exception e) {
                // Speech recognition not available
                runOnUiThread(() -> getBridge().getWebView().evaluateJavascript(
                    "window.onVoiceResult && window.onVoiceResult(null, 'not_available')", null));
            }
        }

        @JavascriptInterface
        public boolean isTTSReady() {
            return ttsReady;
        }
    }

    // ── Handle voice recognition result ─────────────────
    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == SPEECH_REQUEST_CODE) {
            if (resultCode == RESULT_OK && data != null) {
                ArrayList<String> results = data.getStringArrayListExtra(
                    RecognizerIntent.EXTRA_RESULTS);
                if (results != null && !results.isEmpty()) {
                    String text = results.get(0).replace("'", "\\'");
                    getBridge().getWebView().post(() ->
                        getBridge().getWebView().evaluateJavascript(
                            "window.onVoiceResult && window.onVoiceResult('" + text + "', null)", null));
                }
            } else {
                getBridge().getWebView().post(() ->
                    getBridge().getWebView().evaluateJavascript(
                        "window.onVoiceResult && window.onVoiceResult(null, 'cancelled')", null));
            }
        }
    }

    @Override
    protected void onDestroy() {
        if (tts != null) { tts.stop(); tts.shutdown(); }
        super.onDestroy();
    }
}

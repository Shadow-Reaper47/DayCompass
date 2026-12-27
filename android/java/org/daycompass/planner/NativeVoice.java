package org.daycompass.planner;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import android.speech.tts.UtteranceProgressListener;
import java.util.ArrayList;
import java.util.Locale;
import java.util.Set;

/** Only use installed TTS voices and Android's dedicated on-device recognizer. */
final class NativeVoice {
    static final int MICROPHONE = 21;
    private final MainActivity activity;
    private TextToSpeech engine;
    private boolean ready;
    private String pending, activeSpeech;
    private long sequence;
    private SpeechRecognizer recognizer;
    private boolean waitingForPermission;

    NativeVoice(MainActivity activity) { this.activity = activity; }

    void speak(String text) {
        if (text == null || text.trim().isEmpty()) return;
        pending = text;
        if (engine == null) {
            engine = new TextToSpeech(activity, status -> new Handler(activity.getMainLooper()).post(() -> {
                if (engine == null) return;
                ready = status == TextToSpeech.SUCCESS && selectLocalVoice();
                if (!ready) {
                    stopSpeaking();
                    engine.shutdown();
                    engine = null;
                    activity.dispatch("error", "Install an offline text-to-speech voice in Android settings.");
                } else {
                    engine.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                        @Override public void onStart(String id) {}
                        @Override public void onDone(String id) { complete(id, true); }
                        @Override public void onError(String id) { complete(id, false); }
                    });
                    if (pending != null) speak(pending);
                }
            }));
        } else if (ready) {
            pending = null;
            activeSpeech = "nova-" + (++sequence);
            if (engine.speak(text, TextToSpeech.QUEUE_FLUSH, null, activeSpeech) == TextToSpeech.ERROR)
                complete(activeSpeech, false);
        }
    }

    private void complete(String id, boolean ok) {
        activity.runOnUiThread(() -> {
            if (id == null || !id.equals(activeSpeech)) return;
            activeSpeech = null;
            activity.dispatch(ok ? "speechEnded" : "error", ok ? "" : "Could not speak this response.");
        });
    }

    private boolean selectLocalVoice() {
        Set<Voice> voices = engine.getVoices();
        if (voices == null) return false;
        ArrayList<Voice> ranked = new ArrayList<>(voices);
        ranked.sort((a, b) -> Integer.compare(b.getQuality(), a.getQuality()));
        for (Locale locale : new Locale[]{Locale.ENGLISH, Locale.getDefault()}) {
            for (Voice voice : ranked) {
                if (!voice.isNetworkConnectionRequired()
                    && (voice.getFeatures() == null
                        || !voice.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED))
                    && voice.getLocale().getLanguage().equals(locale.getLanguage())
                    && engine.setVoice(voice) == TextToSpeech.SUCCESS) return true;
            }
        }
        return false;
    }

    void stopSpeaking() {
        activeSpeech = null;
        pending = null;
        if (engine != null) engine.stop();
    }

    void listen() {
        cancelListening();
        stopSpeaking();
        if (Build.VERSION.SDK_INT < 31 || !SpeechRecognizer.isOnDeviceRecognitionAvailable(activity)) {
            activity.dispatch("voiceError", "On-device recognition requires Android 12+ and a local speech service.");
            return;
        }
        if (activity.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            waitingForPermission = true;
            activity.requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, MICROPHONE);
            return;
        }
        try {
            recognizer = SpeechRecognizer.createOnDeviceSpeechRecognizer(activity);
            recognizer.setRecognitionListener(new Listener(recognizer));
            recognizer.startListening(new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true));
        } catch (RuntimeException ex) {
            cancelListening();
            activity.dispatch("voiceError", "Could not start on-device speech recognition.");
        }
    }

    void permissionResult(boolean granted) {
        // The user may have stopped listening or left the app during the permission prompt.
        if (!waitingForPermission) return;
        waitingForPermission = false;
        if (granted) listen();
        else activity.dispatch("voiceError", "Microphone permission was denied.");
    }

    void cancelListening() {
        waitingForPermission = false;
        SpeechRecognizer previous = recognizer;
        recognizer = null;
        if (previous != null) {
            previous.cancel();
            previous.destroy();
        }
    }

    void destroy() {
        cancelListening();
        stopSpeaking();
        if (engine != null) engine.shutdown();
        engine = null;
    }

    private final class Listener implements RecognitionListener {
        private final SpeechRecognizer session;
        Listener(SpeechRecognizer session) { this.session = session; }
        public void onResults(Bundle result) {
            if (session != recognizer) return;
            ArrayList<String> matches = result.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
            if (matches == null || matches.isEmpty()) {
                onError(SpeechRecognizer.ERROR_NO_MATCH);
                return;
            }
            cancelListening();
            activity.dispatch("voice", matches.get(0));
        }
        public void onError(int error) {
            if (session != recognizer) return;
            cancelListening();
            activity.dispatch("voiceError", error == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE
                ? "Install the offline voice model for your language in Android settings."
                : "Could not hear a command. Try again or use the keyboard.");
        }
        public void onReadyForSpeech(Bundle params) {}
        public void onBeginningOfSpeech() {}
        public void onRmsChanged(float rms) {}
        public void onBufferReceived(byte[] buffer) {}
        public void onEndOfSpeech() {}
        public void onPartialResults(Bundle result) {}
        public void onEvent(int event, Bundle params) {}
    }
}

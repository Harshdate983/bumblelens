import pyttsx3
import threading

class VoiceFeedback:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.engine.setProperty("rate", 150)
        self.engine.setProperty("volume", 0.9)
        self._lock = threading.Lock()
        self._speaking = False

    def speak(self, text):
        """Speak text in a non-blocking thread."""
        if self._speaking:
            return
        self._speaking = True

        def _run():
            with self._lock:
                try:
                    self.engine.say(text)
                    self.engine.runAndWait()
                finally:
                    self._speaking = False

        threading.Thread(target=_run, daemon=True).start()

    def stop(self):
        try:
            self.engine.stop()
        except Exception:
            pass
        self._speaking = False
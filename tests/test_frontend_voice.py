import re
import unittest
from pathlib import Path


class FrontendVoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html_path = Path(__file__).resolve().parents[1] / "web" / "index.html"
        html = html_path.read_text(encoding="utf-8")
        script = re.search(r"<script>([\s\S]*?)</script>", html)
        if not script:
            raise AssertionError("Inline frontend script was not found")
        cls.html = html
        cls.script = script.group(1)

    def test_conversation_releases_submit_state_before_listening_again(self):
        submit = self.script.split("$('send').onsubmit = async (e) => {", 1)[1]
        submit = submit.split("\n    };", 1)[0]
        reset = submit.index("submitting = false;")
        resume = submit.index("if (conversationMode && !speaking) scheduleListening();")
        self.assertLess(reset, resume)

    def test_conversation_waits_for_silence_and_keeps_listening_between_turns(self):
        result_handler = self.script.split("recognition.onresult = event => {", 1)[1]
        result_handler = result_handler.split("recognition.onerror = event => {", 1)[0]
        self.assertIn("waitForSpeechEnd();", result_handler)
        self.assertNotIn("recognition.stop();", result_handler)
        self.assertIn("}, 2500);", self.script)
        self.assertIn("recognition.continuous = true;", self.script)
        self.assertIn("scheduleListening();", self.script)

    def test_conversation_can_send_interim_transcript_after_silence(self):
        submit = self.script.split("function submitRecognizedSpeech() {", 1)[1]
        submit = submit.split("\n    }", 1)[0]
        self.assertIn("voiceFinalTranscript, voiceInterimTranscript", submit)

    def test_microphone_stops_during_speech_and_manual_interrupt_reopens_it(self):
        reply = self.script.split("function speakReply(text, continueConversation = false) {", 1)[1]
        reply = reply.split("\n    }", 1)[0]
        self.assertIn("(recognitionActive || listeningStartPending)", reply)
        self.assertIn("recognition.stop();", reply)
        self.assertIn("listeningStartPending", reply)
        self.assertNotIn("scheduleListening(150", reply)
        self.assertIn("$('interrupt-toggle').hidden = Boolean(!continueConversation || !conversationMode || !recognition);", reply)
        self.assertIn("scheduleListening(350);", reply)
        interrupt = self.script.split("function interruptAssistant() {", 1)[1]
        interrupt = interrupt.split("\n    }", 1)[0]
        self.assertIn("window.speechSynthesis.cancel();", interrupt)
        self.assertIn("scheduleListening(350);", interrupt)
        self.assertIn('id="interrupt-toggle"', self.html)
        self.assertNotIn("bargeInDetected", self.script)
        schedule = self.script.split("function scheduleListening(", 1)[1]
        schedule = schedule.split("\n    }", 1)[0]
        self.assertIn("|| speaking ||", schedule)


if __name__ == "__main__":
    unittest.main()

"""Exercise bundled previews, pack verification and real offline neural speech."""
import os
from pathlib import Path
import unittest

from playwright.sync_api import expect, sync_playwright

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")
PACK = Path(__file__).resolve().parent / "voice/kitten-nano-08.bin"


class NaturalVoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        cls.browser = cls.driver.chromium.launch(executable_path="/usr/bin/chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.driver.stop()

    def setUp(self):
        p = self.p = self.browser.new_page(viewport={"width": 390, "height": 844})
        self.errors, self.external = [], []
        p.on("pageerror", lambda e: self.errors.append(e.stack))
        p.set_default_timeout(6000)
        # Block all external traffic. A download test may serve mock bytes locally.
        def intercept(route):
            if route.request.url.startswith(URL):
                return route.continue_()
            self.external.append(route.request.url)
            route.abort()
        p.route("https://**/*", intercept)
        p.add_init_script("""
            window.AndroidBackup={speak:s=>window.device=s, schedule(){}, stopListening(){}, stopSpeaking(){}};
            window.clips=[];
            const start=AudioBufferSourceNode.prototype.start;
            AudioBufferSourceNode.prototype.start=function(...args) {
                const b=this.buffer;
                clips.push([b.sampleRate,b.duration,b.getChannelData(0).some(x=>Math.abs(x)>0.01)]);
                return start.apply(this,args);
            };
        """)
        p.goto(URL)
        self.el = p.locator

    def tearDown(self):
        self.p.close()
        self.assertEqual(self.errors + self.external, [])

    def click(self, name):
        self.p.get_by_role("button", name=name, exact=True).first.click()

    def settings(self):
        self.click("Settings")
        self.el("summary").filter(has_text="Nova & voice").click()
        self.el('[name=speaker]').select_option("7")

    def test_setup_local_previews(self):
        for _ in range(7):
            self.click("Continue")
            if self.el("#skipStep").count():
                self.click("Skip this step")
        self.assertEqual(self.el("[name=speaker] optgroup option").count(), 8)
        for n, (speaker, tone) in enumerate([("7", "Friendly"), ("0", "Gentle"), ("6", "Direct")]):
            self.el("[name=speaker]").select_option(speaker)
            self.el("[name=tone]").select_option(tone)
            self.click("Preview Nova")
            self.p.wait_for_function(f"()=>clips.length>{n}")
            self.assertTrue(self.p.evaluate("clips.at(-1)[2]"))
            self.click("Stop")
        self.assertTrue(self.p.evaluate("!speechJob && !db.voice && !packInstalled && !window.device"))

    def test_read_one_reply_and_stop_device_voice(self):
        self.click("Skip setup")
        self.click("Nova")
        self.click("What is next?")
        self.assertFalse(self.p.evaluate("!!window.device || db.voice"))
        self.click("Read aloud")
        self.assertTrue(self.p.evaluate("!!window.device && !db.voice"))
        expect(self.el("#voiceState")).to_have_attribute("data-state", "Speaking")
        self.click("Stop speaking")
        expect(self.el("#stopReading")).to_be_hidden()
        self.click("Read aloud")
        self.p.evaluate("nativeAction('speechEnded', '')")
        expect(self.el("#stopReading")).to_be_hidden()
        self.click("Voice settings")
        expect(self.el('[name=speaker]')).to_be_focused()

    def test_download_then_custom_offline_trial(self):
        self.click("Skip setup")
        self.settings()
        requests = []

        def download(route):
            requests.append(route.request.url)
            route.fulfill(path=str(PACK), headers={"Access-Control-Allow-Origin": "*"})

        self.p.route("https://raw.githubusercontent.com/**", download)
        expect(self.el("#customVoice")).to_be_hidden()
        self.el("#getVoices").click()
        expect(self.el("#packStatus")).to_contain_text("Installed", timeout=30000)
        self.p.unroute("https://raw.githubusercontent.com/**", download)
        self.assertEqual(requests, [self.p.evaluate("voicePackURL")])
        self.el("#voiceText").fill("My next walk is at 8:30.")
        self.el("#voiceText").press("Enter")
        self.assertEqual(self.p.evaluate("speechJob.text"), "My next walk is at 8 30 A M.")
        self.p.wait_for_function("()=>clips.length>0 || !!window.device", timeout=60000)
        self.assertTrue(self.p.evaluate("clips[0][0]===24000 && clips[0][2] && !window.device"))
        self.p.wait_for_function("()=>!speechJob", timeout=60000)
        expect(self.el("#voiceHint")).to_contain_text("finished")
        self.click("Save settings")
        self.assertFalse(self.p.evaluate("!!db.voice || JSON.stringify(localStorage).includes('My next walk')"))

    def test_reject_changed_pack(self):
        self.click("Skip setup")
        self.settings()
        requests = []
        def damaged(route):
            req = route.request
            requests.append((req.url, req.method, req.post_data, req.headers.get("referer")))
            route.fulfill(body=bytes(PACK.stat().st_size), headers={"Access-Control-Allow-Origin": "*"})
        self.p.route("https://raw.githubusercontent.com/**", damaged)
        self.el("#getVoices").click()
        expect(self.el("#packStatus")).to_contain_text("Download failed", timeout=30000)
        self.assertEqual(requests, [(self.p.evaluate("voicePackURL"), "GET", None, None)])
        self.assertEqual(self.p.evaluate('voiceStore("count")'), 0)
        self.el("[name=voice]").check()
        self.click("Save settings")
        expect(self.el("#packStatus")).to_contain_text("Download the voice pack first")

    def test_local_install_live_speech_restart_and_remove(self):
        self.click("Skip setup")
        self.settings()
        with self.p.expect_file_chooser() as chooser:
            self.click("Install from file")
        chooser.value.set_files(PACK)
        expect(self.el("#packStatus")).to_contain_text("Installed", timeout=15000)
        self.el("[name=speechRate]").select_option("1.1")
        self.el("[name=voice]").check()
        self.click("Save settings")
        self.p.reload()
        self.click("Nova")
        self.assertEqual(self.p.evaluate("[db.speaker,db.voice,db.speechRate]"), ["7", True, "1.1"])
        self.assertEqual(self.p.evaluate("spokenText('0m logged today. Next up at 19:05 · Dinner')"),
                         "You have no entries today. Dinner is next at 7 oh 5 P M.")
        self.click("What is next?")
        self.p.wait_for_function("()=>clips.length>0 || !!window.device", timeout=60000)
        self.assertFalse(self.p.evaluate("!!window.device"))
        hz, seconds, audible = self.p.evaluate("clips[0]")
        self.assertEqual(hz, 24000)
        self.assertGreater(seconds, 1)
        self.assertTrue(audible)
        self.click("Stop speaking")
        self.assertTrue(self.p.evaluate("!speechJob"))
        self.settings()
        self.click("Remove voice pack")
        self.click("Confirm removal")
        expect(self.el("[name=speaker]")).to_have_value("device")
        self.assertEqual(self.p.evaluate('voiceStore("count")'), 0)
        self.p.reload()
        self.click("Nova")
        self.click("What is next?")
        self.p.wait_for_function("()=>!!window.device")
        self.assertEqual(self.p.evaluate("clips.length"), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

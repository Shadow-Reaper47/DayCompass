"""Offline bridge contract across isolated phone and desktop profiles."""
import json
import os
import unittest
from playwright.sync_api import expect, sync_playwright

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        cls.browser = cls.driver.chromium.launch(executable_path="/usr/bin/chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.driver.stop()

    def setUp(self):
        self.errors = []
        self.phone = self.browser.new_page(viewport={"width": 360, "height": 760})
        self.pc = self.browser.new_page(viewport={"width": 1280, "height": 820})
        self.phone.add_init_script("""window.AndroidBackup = {
          schedule(s){window.lastSchedule=JSON.parse(s)},notificationsEnabled(){return true},
          stopListening(){},stopSpeaking(){},saveAs(text,name){window.saved={text,name}}
        }""")
        self.pc.add_init_script("window.chrome.webview={postMessage(){}}")
        for page in (self.pc, self.phone):
            page.set_default_timeout(4000)
            page.on("pageerror", lambda e: self.errors.append(str(e)))
            page.goto(URL)
            self.click(page, "Skip setup")
            page.context.set_offline(True)

    def tearDown(self):
        for page in (self.pc, self.phone):
            page.close()
        self.assertEqual([], self.errors)

    @staticmethod
    def click(page, name):
        page.get_by_role("button", name=name, exact=True).first.click()

    def open_backup(self, page):
        self.click(page, "Settings")
        page.locator("summary").filter(has_text="Backup & restore").click()

    def restore(self, page, name, data):
        self.open_backup(page)
        page.locator("#backup").set_input_files({
            "name": name, "mimeType": "application/octet-stream", "buffer": data,
        })
        self.click(page, "Replace data from backup")
        self.click(page, "Confirm replacement")
        expect(page.locator("dialog")).to_be_hidden()

    def test_offline_android_desktop_round_trip(self):
        self.phone.evaluate("""() => {
          db.name="Alex"; db.matters="Music 🎵";
          db.theme="AMOLED"; db.density="tight"; db.textSize="large";
          db.dashboard={order:["care","log"],hidden:["plan"],layout:"compact",tools:["find"]};
          db.goals=[{id:'goal',title:'Practice',min:90}];
          db.logs=[{id:'entry',title:'Piano',date:today(),time:'08:00',cat:'Focus',
            min:30,rating:5,goal:'goal',notes:'नमस्ते',file:{name:'notes.txt',base64:btoa('ABC')}}];
          db.voice=db.remind=db.androidUsage=true;
          persist();
        }""")
        self.open_backup(self.phone)
        self.click(self.phone, "Export backup")
        saved = self.phone.evaluate("window.saved")
        self.assertTrue(saved["name"].endswith(".daycompass"))
        original = json.loads(saved["text"])
        self.assertFalse({"voice", "remind", "androidUsage"} & original.keys())
        self.restore(self.pc, saved["name"], saved["text"].encode())
        self.assertEqual(self.pc.evaluate("goalStats(db.goals[0],today()).value"), 30)
        expect(self.pc.locator(".dashboard")).to_have_attribute("data-layout", "compact")
        expect(self.pc.locator("[data-panel=plan]")).to_have_count(0)
        expect(self.pc.locator("body")).to_have_attribute("data-density","tight")
        self.open_backup(self.pc)
        with self.pc.expect_download() as event:
            self.click(self.pc, "Export backup")
        file = event.value
        data = file.path().read_bytes()
        self.assertEqual(json.loads(data), original)
        self.click(self.phone, "Close")
        self.restore(self.phone, file.suggested_filename, data)
        self.assertEqual(self.phone.evaluate("db"), original)

    def test_recent_midnight_and_private_scheduling(self):
        self.phone.evaluate("""() => {
          Date.now = () => when(today(),"00:10");
          db.remind=true; db.quietFrom=db.quietTo="00:00";
          db.plan=["23:09","23:45","00:15"].map((time,i)=>({...db.plan[0],time,id:'r'+i}));
          schedulePhone();
        }""")
        queue = self.phone.evaluate("window.lastSchedule")
        self.assertTrue(queue["enabled"])
        self.assertEqual(queue["profile"], "main")
        self.assertEqual(len(queue["recent"]), 1)
        self.assertTrue(queue["recent"][0]["id"].startswith("r1@"))
        self.assertTrue(queue["reminders"][0]["id"].startswith("r2@"))
        self.phone.evaluate("""() => {
            setMove(lastSchedule.recent[0].id,'skip')
            localStorage.setItem(pinKey(),JSON.stringify({salt:'test',hash:'test'}))
            schedulePhone()
        }""")
        queue = self.phone.evaluate("window.lastSchedule")
        self.assertTrue(queue["private"])
        self.assertEqual(queue["recent"], [])
        self.assertEqual({r["title"] for r in queue["reminders"]}, {"Planned activity"})
        self.phone.evaluate("db.remind=false;schedulePhone()")
        self.assertFalse(self.phone.evaluate("lastSchedule.enabled"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

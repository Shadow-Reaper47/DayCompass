"""Offline first-run, upgrade and interactive tutorial tests."""
import os
from pathlib import Path
import unittest

from playwright.sync_api import expect, sync_playwright

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")


class FirstRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        cls.browser = cls.driver.chromium.launch(executable_path="/usr/bin/chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.driver.stop()

    def setUp(self):
        self.p = self.browser.new_page(viewport={"width": 360, "height": 760})
        self.p.set_default_timeout(3500)
        self.errors = []
        self.p.on("pageerror", lambda e: self.errors.append(e.stack))
        self.js = self.p.evaluate
        self.el = self.p.locator

    def tearDown(self):
        self.p.close()
        self.assertEqual(self.errors, [])

    def click(self, label):
        self.p.get_by_role("button", name=label, exact=True).first.click()

    def field(self, name):
        return self.el(f'dialog [name="{name}"]')

    def advance(self, n=1):
        for _ in range(n):
            self.click("Continue")
            if self.el("#skipStep").count():
                self.click("Skip this step")

    def test_rc5_profile_survives_upgrade_and_dashboard_customization(self):
        """Load the previous shipped APK's planner on the same origin as the new host."""
        import io
        import subprocess
        from zipfile import ZipFile

        tag = "v0.3.0-rc.5"
        if subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}"],
                          stdout=subprocess.DEVNULL).returncode:
            if os.getenv("GITHUB_ACTIONS"):
                self.fail(f"Missing upgrade fixture tag {tag}")
            self.skipTest(f"Fetch {tag} to run the upgrade test")
        apk = subprocess.check_output(["git", "show", f"{tag}:downloads/DayCompass.apk"])
        with ZipFile(io.BytesIO(apk)) as archive:
            old = archive.read("assets/index.html")
        self.p.route(URL, lambda route: route.fulfill(content_type="text/html", body=old), times=1)
        self.p.goto(URL)
        self.click("Skip setup")
        before = self.js("""() => {
          db.name="Taylor";
          db.goals=[{id:"goal",title:"Reading",min:90}];
          db.logs=[{id:"entry",title:"Chapter 1",cat:"Study",notes:"Test note",
                    time:"09:00",date:today(),min:25,rating:5,goal:"goal"}];
          db.running={title:"Music",cat:"Study",start:Date.now()-60000};
          if (!persist()) throw Error("Could not create RC 5 profile");
          return db;
        }""")
        self.click("Settings")
        self.el("summary").filter(has_text="Backup & restore").click()
        with self.p.expect_download() as exported:
            self.click("Export backup")
        backup = exported.value
        self.p.reload()
        expect(self.el("dialog")).to_be_hidden()
        expect(self.el("#tools .running")).to_be_visible()
        self.assertEqual(self.js("db"), before)
        self.click("Customize Today")
        self.field("layout").select_option("compact")
        self.click("Save dashboard")
        self.p.reload()
        expect(self.el(".dashboard")).to_have_attribute("data-layout", "compact")
        after = self.js("db")
        after.pop("dashboard")
        self.assertEqual(after, before)
        self.assertEqual(self.js("goalStats(db.goals[0],today()).value"), 25)

        # A different APK certificate requires a fresh installation and file import.
        target = self.browser.new_page()
        try:
            target.goto(URL)
            target.context.set_offline(True)
            def click(name):
                target.get_by_role("button", name=name, exact=True).first.click()
            click("Skip setup")
            click("Settings")
            target.locator("summary").filter(has_text="Backup & restore").click()
            target.locator("#backup").set_input_files({
                "name": backup.suggested_filename, "mimeType": "application/octet-stream",
                "buffer": backup.path().read_bytes(),
            })
            click("Replace data from backup")
            target.locator("[name=restoreTimer]").select_option("resume")
            click("Confirm replacement")
            expect(target.locator("dialog")).to_be_hidden()
            for field in ("logs", "goals", "running", "name", "plan"):
                self.assertEqual(target.evaluate("field => db[field]", field), before[field])
        finally:
            target.close()

    def test_offline_personalization_and_pin(self):
        self.p.add_init_script("""
            window.AndroidBackup={schedule: s=>window.schedule=JSON.parse(s),
              notificationsEnabled:()=>false, requestNotifications:()=>window.requested=true,
              stopListening(){}, stopSpeaking(){}}
        """)
        self.p.goto(URL)
        self.p.context.set_offline(True)
        self.field("name").fill("River <&>")
        self.advance()
        self.click("Reading")
        self.click("Back")
        self.assertEqual(self.field("name").input_value(), "River <&>")
        self.advance()
        self.assertEqual(self.field("matters").input_value(), "Reading")
        self.advance()
        self.click("Clear all")
        self.advance()
        expect(self.el("[role=alert]")).to_contain_text("Select a category")
        self.click("Select all")
        self.field("extra").fill("Piano, Gardening")
        self.advance()
        self.el('input[value="Clean shoes"]').uncheck()
        self.advance()
        self.field("goal").fill("Read books")
        self.field("target").fill("100")
        self.advance()
        self.p.get_by_label("Read a chapter · 20m").check()
        self.p.get_by_label("Read a chapter start").fill("17:30")
        self.el('input[name=days][value="0"]').uncheck()
        self.advance()
        self.field("faith").select_option("Christian")
        self.field("prayer0").fill("06:15")
        self.advance()
        self.field("tone").select_option("Gentle")
        self.advance()
        self.field("remind").check()
        self.advance()
        self.click("Midnight")
        self.advance()
        self.field("pin").fill("0024")
        self.field("repeat").fill("7890")
        self.advance()
        expect(self.el("[role=alert]")).to_contain_text("match")
        self.field("repeat").fill("0024")
        self.advance()
        self.assertTrue(self.js("!hasPin() && !localStorage.getItem(key) && !window.requested"))
        self.el("[data-revise=goal]").click()
        self.field("target").fill("120")
        self.click("Review")
        self.field("tour").uncheck()
        self.click("Finish setup")
        expect(self.el("dialog")).to_be_hidden()
        self.assertTrue(self.js("""valid(db) && db.name==="River <&>" && db.theme==="Midnight" &&
            db.tone==="Gentle" && db.enabled.includes("Piano") && db.matters==="Reading" &&
            db.chores.length===3 && db.goals[0].min===120 && db.remind && window.requested &&
            db.plan.find(r=>r.prayer==="Christian0").time==="06:15" &&
            db.plan.some(r=>r.title==="Read a chapter" && r.time==="17:30" && r.days==="123456") &&
            !db.pin && !setup && hasPin() && !localStorage.getItem(pinKey()).includes('"0024"')"""))
        self.p.context.set_offline(False)
        self.p.reload()
        self.assertTrue(self.js("locked && !setup"))
        self.field("pin").fill("0024")
        self.click("Unlock")
        expect(self.el("dialog")).to_be_hidden()
        expect(self.el("#coach")).to_be_hidden()
        expect(self.el("h1")).to_contain_text("River <&>")

    def test_explicit_skips_and_validation(self):
        self.p.goto(URL)
        for field, message in (("name", "No name"), ("matters", "No priorities")):
            self.field(field).fill("  ")
            self.click("Continue")
            expect(self.el("[role=alert]")).to_contain_text(message)
            expect(self.field(field)).to_be_visible()
            self.click("Skip this step")
        self.advance()
        expect(self.el(".question")).to_contain_text("Clean your shoes")
        for box in self.field("chores").all():
            box.uncheck()
        self.click("Continue")
        expect(self.el("[role=alert]")).to_contain_text("No tasks")
        self.click("Skip this step")
        expect(self.el(".question")).to_contain_text("Goal title (optional)")
        expect(self.field("target")).to_be_disabled()
        self.click("Continue")
        expect(self.el("[role=alert]")).to_contain_text("No goal title")
        self.field("goal").fill("Stretch")
        expect(self.el("#skipStep")).to_have_count(0)
        self.field("target").fill("")
        self.click("Continue")
        self.assertTrue(self.field("target").evaluate("el=>el.validity.valueMissing"))
        self.field("goal").fill("")
        self.advance()
        for box in self.field("routine").all():
            box.uncheck()
        self.click("Continue")
        expect(self.el("[role=alert]")).to_contain_text("No routines")
        self.click("Skip this step")
        expect(self.el(".question")).to_contain_text("Religion (optional)")
        self.click("Continue")
        expect(self.el("[role=alert]")).to_contain_text("No religion")
        self.click("Skip this step")
        self.advance(3)
        self.click("Continue")
        expect(self.el("[role=alert]")).to_contain_text("No PIN")
        self.click("Skip this step")
        self.field("tour").uncheck()
        self.click("Finish setup")
        self.assertTrue(self.js("!db.plan.length && !db.goals.length && !db.chores.length && !hasPin()"))

    def test_previews_preferences_and_review_scroll(self):
        self.p.add_init_script("""
            window.calls=[]
            window.AndroidBackup={schedule(){}, notificationsEnabled:()=>true,
              speak:text=>calls.push(text), stopListening(){}, stopSpeaking:()=>calls.push("stopped")}
        """)
        self.p.goto(URL)
        self.p.context.set_offline(True)
        self.advance(5)
        self.field("adapt").uncheck()
        self.advance(2)
        self.field("tone").select_option("Gentle")
        self.click("Preview Nova")
        self.assertEqual(self.js("calls[0]"), self.el("#voiceSample").inner_text())
        self.assertIn("own pace", self.js("calls[0]"))
        self.assertFalse(self.js("!!db.voice"))
        self.field("tone").select_option("Direct")
        self.assertEqual(self.js("calls.at(-1)"), "stopped")
        self.click("Preview Nova")
        self.assertEqual(self.js("calls.at(-1)"), "Your morning walk starts at eight.")
        self.field("voice").check()
        self.advance()
        self.assertEqual(self.js("calls.at(-1)"), "stopped")
        self.field("remind").check()
        self.field("sound").check()
        self.field("gaps").uncheck()
        self.field("missed").select_option("mark")
        self.advance()
        self.assertEqual(self.el(".theme-group b").all_text_contents(), ["System (default)", "Light", "Dark"])
        self.assertTrue(self.js("""[...document.querySelectorAll('.theme-group')].every((group, i)=>
            [...group.querySelectorAll('button')].every(b=>i===0 ? b.dataset.theme==="System" :
            !!palettes[b.dataset.theme][4] === (i===2)))"""))
        self.click("Pine")
        self.field("motion").select_option("off")
        expect(self.el("#previewMotion")).to_be_disabled()
        self.field("motion").select_option("full")
        self.click("Replay animation")
        self.assertTrue(self.js("$('#motionSample').getAnimations().length===1"))
        self.advance(2)
        for width,height in ((320,568),(844,390),(1280,800)):
            self.p.set_viewport_size({"width":width,"height":height})
            self.assertTrue(self.js("""() => {
                const q=$('.question'), before=scrollY
                q.scrollTop=q.scrollHeight
                scrollBy(0, 120)
                return scrollY===before && q.scrollTop>0 && form.scrollHeight===form.clientHeight &&
                    modal.scrollHeight===modal.clientHeight && q.scrollWidth<=q.clientWidth &&
                    $('.setup-below').getBoundingClientRect().bottom<=innerHeight+1
            }"""),width)
        self.el("[data-revise=pin]").click()
        self.field("pin").fill("1234")
        self.field("repeat").fill("5678")
        self.click("Review")
        expect(self.el("[role=alert]")).to_contain_text("match")
        self.click("Back")
        self.field("tour").uncheck()
        self.click("Finish setup")
        self.assertTrue(self.js("""!hasPin() && db.motion==='full' && db.theme==='Pine' && db.voice &&
            db.sound && !db.gaps && db.missed==='mark' && db.plan.every(r=>!r.adapt) &&
            !document.documentElement.classList.contains('setting-up')"""))

    def test_settings_windows_voice_error_and_reduced_motion(self):
        self.p.add_init_script("window.calls=[];window.chrome.webview={postMessage:s=>calls.push(JSON.parse(s))}")
        self.p.emulate_media(reduced_motion="reduce")
        self.p.goto(URL)
        self.click("Skip setup")
        self.click("Settings")
        self.el("summary").filter(has_text="App & installation").click()
        version = Path(__file__).with_name("VERSION").read_text().strip().removeprefix("v")
        expect(self.el("dialog")).to_contain_text(f"DayCompass {version} ·")
        self.el("summary").filter(has_text="Appearance & motion").click()
        self.assertEqual(self.el("select[name=theme] optgroup").count(), 3)
        self.field("motion").select_option("full")
        expect(self.el("#previewMotion")).to_be_disabled()
        expect(self.el("#motionHint")).to_contain_text("device limits motion")
        self.el("summary").filter(has_text="Nova & voice").click()
        self.click("Preview Nova")
        self.assertTrue(self.js("calls.at(-1).type==='speak' && !calls.some(c=>c.type==='listen')"))
        self.js("nativeAction('error','Install a local voice')")
        expect(self.el("#voiceHint")).to_contain_text("Install a local voice")
        expect(self.el("#stopPreview")).to_be_hidden()
        self.assertFalse(self.field("voice").is_checked())

    def test_skip_and_upgrade(self):
        self.p.goto(URL)
        self.click("Skip setup")
        self.p.reload()
        expect(self.el("dialog")).to_be_hidden()
        self.js("""db.name='Original'
            db.logs=[{...db.plan[1], id:'log1', date:today(), rating:4}]
            db.goals=[{id:'goal1', title:'Read', min:60}]
            db.plan[1].time='08:35'
            persist()
            localStorage.removeItem(setupKey())""")
        self.p.reload()
        expect(self.el("dialog")).to_be_hidden()
        before = self.js("db")
        self.click("Settings")
        self.click("Guided setup")
        self.field("name").fill("Changed")
        self.advance()
        self.click("Cancel")
        self.assertEqual(self.js("db"), before)
        self.click("Settings")
        self.click("Guided setup")
        self.field("name").fill("Updated")
        for _ in range(12):
            if self.el("dialog #setup-title").inner_text() == "Ready to make it yours?":
                break
            self.advance()
        self.click("Finish setup")
        self.click("Skip tour")
        self.assertEqual(self.js("db.name"), "Updated")
        for key in ("logs", "goals", "plan"):
            self.assertEqual(self.js("db."+key), before[key])
        self.p.reload()
        expect(self.el("dialog")).to_be_hidden()
        expect(self.el("#coach")).to_be_hidden()

    def test_walkthrough_and_replay(self):
        self.p.add_init_script("window.calls=[];window.chrome.webview={postMessage:s=>calls.push(JSON.parse(s))}")
        self.p.goto(URL)
        self.assertTrue(self.js("calls.some(c=>c.type==='ready')"))
        for width, height in ((320, 600), (1280, 800)):
            self.p.set_viewport_size({"width":width, "height":height})
            if width == 320:
                for _ in range(11):
                    self.assertTrue(self.js("form.scrollWidth<=form.clientWidth && $('.question').scrollWidth<=$('.question').clientWidth"))
                    self.advance()
                self.click("Finish setup")
            else:
                self.click("Settings")
                self.click("Replay tour")
            self.click("Log activity")
            self.field("title").fill("Tour walk")
            self.click("Save activity")
            self.click("Next tip")
            self.click("Back")
            self.el("#topics select").select_option("6")
            self.assertEqual(self.js("view"), "Reminders")
            self.el("#topics select").select_option("0")
            for index in range(15):
                self.assertTrue(self.js("""(() => {
                    const target=$('.guide-target')?.getBoundingClientRect();
                    const panel=coach.getBoundingClientRect()
                    return target && target.top >= -1 && target.top < innerHeight &&
                        (target.top < panel.top || target.right < panel.left) &&
                        document.documentElement.scrollWidth<=innerWidth
                })()"""), (width,index,self.js("view")))
                self.click("Finish tour" if index == 14 else "Next tip")
            expect(self.el("#coach")).to_be_hidden()
            self.assertEqual(self.js("view"), "Today")
        self.assertEqual(self.js("db.logs.length"), 2)

if __name__ == "__main__":
    unittest.main()

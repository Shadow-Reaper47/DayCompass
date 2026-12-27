"""Keyboard, narrow layout and privacy controls on the shared DayCompass UI."""
import os
import unittest

from playwright.sync_api import expect, sync_playwright

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")


class Access(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path="/usr/bin/chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.p = self.browser.new_page(viewport={"width": 360, "height": 760})
        self.p.set_default_timeout(2500)
        self.errors = []
        self.p.on("pageerror", lambda error: self.errors.append(str(error)))
        self.p.goto(URL)
        self.click("Skip setup")
        self.el, self.js = self.p.locator, self.p.evaluate

    def tearDown(self):
        self.p.close()
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.p.get_by_role("button", name=name, exact=True).first.click()

    def test_quick_actions_keyboard_and_future_date(self):
        for width in (320, 960, 1280):
            self.p.set_viewport_size({"width": width, "height": 760})
            self.click("Quick actions")
            expect(self.el("#quickQuery")).to_be_focused()
            self.assertTrue(self.js("document.documentElement.scrollWidth<=innerWidth && modal.scrollWidth<=modal.clientWidth"))
            self.el("#quickQuery").fill("nonsense")
            expect(self.el("#quickHint")).to_contain_text("No results")
            self.el("#quickQuery").fill("timer")
            self.p.keyboard.press("ArrowDown")
            expect(self.el("#quickList button:visible")).to_be_focused()
            self.p.keyboard.press("ArrowUp")
            expect(self.el("#quickQuery")).to_be_focused()
            self.p.keyboard.press("Escape")
        self.p.keyboard.press("Control+k")
        self.el("#quickQuery").fill("goals")
        self.p.keyboard.press("Enter")
        expect(self.el("main h1")).to_have_text("Goals")
        self.p.keyboard.press("Alt+1")
        self.click("Next")
        self.p.keyboard.press("Alt+l")
        expect(self.el('dialog [name=once]')).to_have_value(self.js("shift(today(),1)"))
        self.p.keyboard.press("Escape")
        self.p.keyboard.press("Control+Shift+f")
        expect(self.el("#activityQuery")).to_be_focused()

    def test_shortcuts_protect_forms_tour_and_lock(self):
        self.p.keyboard.press("Alt+l")
        self.el('dialog [name=title]').fill("Walk")
        self.p.keyboard.press("Alt+4")
        self.p.keyboard.press("Control+k")
        expect(self.el('dialog [name=title]')).to_have_value("Walk")
        self.click("Save activity")
        self.p.keyboard.press("Control+z")
        self.assertEqual(self.js("db.logs.length"), 0)
        self.p.keyboard.press("Alt+6")
        self.el("#askNova input").fill("Draft")
        self.p.keyboard.press("Alt+1")
        expect(self.el("#askNova input")).to_have_value("Draft")
        self.js("startTour()")
        self.p.keyboard.press("Alt+4")
        self.assertEqual(self.js("view"), "Today")
        self.click("Skip tour")
        self.js("locked=true")
        self.p.keyboard.press("Control+k")
        self.p.keyboard.press("Alt+l")
        expect(self.el("dialog")).to_be_hidden()

    def test_keyboard_and_named_dialog(self):
        self.p.keyboard.press("Tab")
        expect(self.el("#skipNav")).to_be_focused()
        self.p.keyboard.press("Enter")
        expect(self.el("main")).to_be_focused()
        self.click("Log activity")
        expect(self.p.get_by_role("dialog", name="Log activity")).to_be_visible()
        self.el('[name=title]').fill("Read")
        self.p.keyboard.press("Escape")
        expect(self.el("[data-act=keepEditing]")).to_be_focused()
        self.p.keyboard.press("Enter")
        expect(self.el('[name=title]')).to_be_focused()
        self.p.keyboard.press("Escape")
        self.click("Discard changes")
        expect(self.el('[data-act=log]').last).to_be_focused()

    def test_mobile_week_and_page_headings(self):
        for view in ["Today", "Timetable", "Goals", "Nova", "Calendar", "Week"]:
            self.click(view)
            expect(self.el("main h1")).to_have_count(1)
            self.assertTrue(self.js("document.documentElement.scrollWidth<=innerWidth"))
        cells = self.el(".goal-heat button")
        self.assertEqual(cells.count(), 84)
        self.assertTrue(cells.evaluate_all("els=>els.every(e=>e.offsetWidth>=24 && e.offsetHeight>=24)"))
        active = self.el('.goal-heat [tabindex="0"]')
        expect(active).to_have_count(1)
        active.focus()
        original = active.get_attribute("data-val")
        self.assertTrue(self.js("document.querySelector('.goal-heat').scrollWidth<=document.querySelector('.goal-heat').clientWidth"))
        self.p.keyboard.press("ArrowUp")
        expect(active).to_be_focused()
        self.assertEqual(active.get_attribute("data-val"), self.js(f"shift('{original}',-7)"))
        self.p.set_viewport_size({"width":700, "height":800})
        self.p.keyboard.press("ArrowLeft")
        expect(active).to_have_attribute("data-val", self.js(f"shift('{original}',-14)"))
        self.p.keyboard.press("Enter")
        expect(self.el("main h1")).to_be_focused()

    def test_redraw_and_draft(self):
        self.click("Calendar")
        forward = self.el('[data-cal-move="1"]')
        forward.press("Enter")
        expect(forward).to_be_focused()
        self.click("Nova")
        question = self.el("#askNova input")
        question.fill("How was my week?")
        self.click("What is next?")
        expect(question).to_have_value("How was my week?")
        question.press("Enter")
        expect(question).to_be_focused()
        expect(question).to_have_value("")
        expect(self.el("#novaAnnouncement")).not_to_be_empty()

    def test_find_settings_and_reduced_motion(self):
        self.p.emulate_media(reduced_motion="reduce")
        self.click("Settings")
        search = self.el("#findSetting")
        search.fill("unlisted")
        expect(self.el("#searchStatus")).to_contain_text("No matching")
        search.fill("delete")
        search.press("Enter")
        expect(self.el("summary").filter(has_text="Profiles & privacy")).to_be_focused()
        expect(self.el("[data-act=profiles]")).to_be_visible()
        search.fill("animation")
        search.press("Enter")
        expect(self.el("[name=motion]")).to_be_visible()
        expect(self.el("#motionHint")).to_contain_text("device limits motion")
        self.assertTrue(self.js("modal.scrollWidth<=modal.clientWidth"))

    def test_private_reminders_without_pin(self):
        self.p.add_init_script("""window.AndroidBackup={schedule:json=>window.batch=JSON.parse(json),
            notificationsEnabled:()=>true,stopSpeaking(){},stopListening(){}}""")
        self.p.reload()
        self.click("Settings")
        self.el("summary").filter(has_text="Schedule & reminders").click()
        self.el("[name=remind]").check()
        self.el("[name=privateReminders]").check()
        self.click("Save settings")
        self.p.reload()
        self.assertTrue(self.js("!hasPin() && batch.private && batch.reminders.length>0"))
        self.assertTrue(self.js("batch.reminders.every(r=>r.title==='Planned activity')"))

    def test_uninstall_handoff_requires_confirmation(self):
        for mode in ["installed", "portable", "android"]:
            with self.subTest(mode=mode):
                page = self.browser.new_page(viewport={"width": 360, "height": 760})
                page.set_default_timeout(4000)
                page.add_init_script("window.commands=[];" + ("""
                    window.AndroidBackup={schedule(){}, stopListening(){}, stopSpeaking(){},
                        uninstall(){commands.push("android")},saveAs(s,n){window.backupName=n}}
                """ if mode == "android" else """
                    window.chrome.webview={postMessage(s){
                        const command=JSON.parse(s)
                        if(command.type==="uninstall") commands.push(command.text)
                    }}
                """))
                try:
                    page.goto(URL)
                    def click(name):
                        page.get_by_role("button", name=name, exact=True).first.click()
                    click("Skip setup")
                    if mode != "android":
                        page.evaluate("mode=>nativeAction('installation',mode)",mode)
                    page.evaluate("()=>{db.name='Demo';persist()}")
                    def open_dialog():
                        click("Settings")
                        page.locator("#findSetting").fill("uninstall")
                        page.locator("#findSetting").press("Enter")
                        click("Uninstall DayCompass")
                    open_dialog()
                    confirm = page.locator("dialog button.primary")
                    expect(confirm).to_be_disabled()
                    click("Cancel")
                    self.assertEqual(page.evaluate("commands"), [])
                    open_dialog()
                    if mode == "android":
                        click("Export backup")
                        self.assertTrue(page.evaluate("backupName.endsWith('.daycompass')"))
                    self.assertEqual(page.evaluate("commands"), [])
                    page.locator('[name=confirmRemoval]').check()
                    confirm.click()
                    expect(confirm).to_be_disabled()
                    self.assertEqual(page.evaluate("commands"), [mode])
                    self.assertEqual(page.evaluate("JSON.parse(localStorage.getItem(key)).name"), "Demo")
                finally:
                    page.close()

    def test_pin_edit_cannot_finish_after_dismissal(self):
        self.click("Settings")
        self.el("summary").filter(has_text="Profiles & privacy").click()
        self.click("Set profile PIN")
        self.el("[name=pin]").fill("6789")
        self.el("[name=repeat]").fill("6789")
        self.js("() => { digest=()=>new Promise(resolve=>window.completeDigest=resolve) }")
        self.click("Save")
        self.p.wait_for_function("()=>!!window.completeDigest")
        self.p.keyboard.press("Escape")
        self.js("completeDigest('synthetic')")
        self.assertFalse(self.js("hasPin()"))

    def test_idle_lock_and_draft_resume(self):
        self.p.clock.install()
        self.click("Settings")
        self.el("summary").filter(has_text="Profiles & privacy").click()
        self.click("Set profile PIN")
        self.el("[name=pin]").fill("6789")
        self.el("[name=repeat]").fill("6789")
        self.el("[name=idleMinutes]").select_option("1")
        self.click("Save")
        expect(self.el("dialog")).to_be_hidden()
        self.click("Log activity")
        self.el("[name=title]").fill("Draft")
        self.p.clock.fast_forward(45000)
        expect(self.el("#idleWarning")).to_be_visible()
        self.el("[name=title]").press("End")
        expect(self.el("#idleWarning")).to_have_count(0)
        self.p.clock.fast_forward(20000)
        expect(self.el("[name=title]")).to_have_value("Draft")
        self.p.clock.fast_forward(42000)
        expect(self.el("[name=pin]")).to_be_focused()
        self.assertTrue(self.js("locked && !main.innerHTML && !form.elements.title"))
        self.el("[name=pin]").fill("6789")
        self.click("Unlock")
        expect(self.el("[name=title]")).to_have_value("Draft")
        expect(self.p.get_by_role("dialog",name="Log activity")).to_be_visible()


if __name__ == "__main__":
    unittest.main(verbosity=2)

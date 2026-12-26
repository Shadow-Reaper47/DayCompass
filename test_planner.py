"""Planner regressions. Each case runs in a new browser profile."""
import json
import os
import unittest

from playwright.sync_api import sync_playwright, expect


class Planner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        cls.browser = cls.driver.chromium.launch(executable_path="/usr/bin/chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.driver.stop()

    def setUp(self):
        self.page = self.browser.new_page(viewport={"width": 390, "height": 840})
        self.page.set_default_timeout(3500)
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(e.stack))
        self.page.goto(os.environ.get("DAYCOMPASS_URL", "http://127.0.0.1:17349/"))
        self.page.get_by_role("button", name="Skip setup").click()
        self.js = self.page.evaluate

    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors, [])

    def click(self, label):
        self.page.get_by_role("button", name=label, exact=True).first.click()

    def field(self, name):
        return self.page.locator(f'dialog [name="{name}"]')

    def test_zero_quantity_is_not_a_full_unit(self):
        self.js("""db.logs=[{id:'water',date:today(),title:'Water',time:'12:00',
                  cat:'Water',min:1,rating:3,quantity:0}];persist()""")
        self.click("Life log")
        expect(self.page.locator('[data-val="Water"]')).to_contain_text("0 cups")

    def test_duration_edit_keeps_skips_and_reschedules(self):
        original = self.js("""() => {
            setMove('r1@'+today(), 'skip')
            setMove('r1@'+shift(today(),1), '09:30')
            setMove('r2@'+today(), '11:00')
            return db.moves
        }""")
        self.click("Timetable")
        self.page.locator('[data-act=routine][data-val=r1]').click()
        self.field("min").fill("42")
        self.click("Save routine")
        self.page.reload()
        self.assertEqual(self.js("db.plan[1].min"), 42)
        self.assertEqual(self.js("db.moves"), original)

    def test_close_and_escape_require_a_decision(self):
        self.click("Log activity")
        self.page.keyboard.press("Escape")
        self.assertFalse(self.js("modal.open"))
        self.click("Log activity")
        self.field("title").fill("Unsaved")
        self.click("Close")
        self.assertTrue(self.js("modal.open"))
        self.click("Keep editing")
        self.assertEqual(self.field("title").input_value(), "Unsaved")
        self.page.keyboard.press("Escape")
        self.click("Discard changes")
        self.assertFalse(self.js("modal.open"))
        self.assertEqual(self.js("db.logs"), [])

    def test_pin_lock_restores_form_and_attachment(self):
        self.js("""async () => {
            const salt = id(), hash = await digest('4521', salt)
            localStorage.setItem(pinKey(), JSON.stringify({salt, hash}))
        }""")
        self.click("Log activity")
        self.field("title").fill("Secret draft")
        self.field("notes").fill("Continue after unlock")
        self.page.locator("#attachment").set_input_files(
            {"name": "note.txt", "mimeType": "text/plain", "buffer": b"hello"})
        self.js("nativeAction('hide')")
        self.assertTrue(self.js("locked && !form.elements.title && !main.innerHTML"))
        self.field("pin").fill("4521")
        self.click("Unlock")
        expect(self.field("pin")).to_have_count(0)
        self.assertTrue(self.js("modal.open"))
        self.assertEqual(self.field("title").input_value(), "Secret draft")
        self.click("Save activity")
        expect(self.page.locator("dialog")).to_be_hidden()
        self.assertEqual(self.js("db.logs[0].notes"), "Continue after unlock")
        self.assertEqual(self.js("atob(db.logs[0].file.base64)"), "hello")

    def test_attachment_alone_triggers_discard_warning(self):
        self.click("Log activity")
        self.page.locator("#attachment").set_input_files(
            {"name": "notes.txt", "mimeType": "text/plain", "buffer": b"hello"})
        self.click("Close")
        self.assertTrue(self.js("modal.open"))
        self.click("Discard changes")

    def test_daily_care_only_up_to_today(self):
        self.click("Next")
        button = self.page.locator("[data-act=check]").first
        button.dispatch_event("click")
        self.assertEqual(self.js("db.complete"), {})
        self.assertTrue(button.is_disabled())
        self.click("Previous")
        button.click()
        self.assertEqual(self.js("db.complete[today()]"), ["Make the bed"])

    def test_skipped_duplicate_does_not_claim_evening_or_train_it(self):
        self.js("""() => {
            const breakfast = db.plan[1]
            db.plan = [breakfast, {...breakfast, id:'late', time:'19:00'}]
            for (let i=0; i<3; i++) {
                const date = shift(today(), -i)
                setMove(instance(breakfast,date), 'skip')
                db.logs.push({...breakfast, id:id(), date, time:'07:42', rating:4})
            }
            draw()
        }""")
        self.assertEqual(self.js("remaining(today()).map(r=>r.id)"), ["late"])
        self.assertEqual(self.js("scheduled(today()).map(r=>r.time)"), ["19:00"])
        self.js("db.logs[0].time='19:10';draw()")
        self.assertEqual(self.js("remaining(today())"), [])

    def test_overnight_busy_intervals(self):
        self.js("""() => {
            const date = shift(today(), -1)
            db.plan = [{...db.plan[6], once:date, time:'23:30', min:555}]
        }""")
        self.assertEqual(self.js("nextSlot(today(),30,0,'r6')"), "08:45")
        self.js("""() => {
            db.logs = [{...db.plan[0],date:shift(today(),-1),time:'23:00',min:660}]
            db.plan = []
        }""")
        self.assertEqual(self.js("nextSlot(today(),30,540)"), "10:00")
        self.js("db.logs[0].date=shift(today(),-2);db.logs[0].min+=1440")
        self.assertEqual(self.js("nextSlot(today(),30,540)"), "10:00")

    def test_long_stopwatch_survives_edit_and_validation(self):
        self.js("db.running={title:'Trip',cat:'Other',start:Date.now()-1600*60000};save()")
        self.click("Stopwatch")
        self.click("Stop & log")
        self.assertEqual(self.field("min").input_value(), "1600")
        self.click("Save activity")
        self.page.locator("[data-act=edit]").first.click()
        self.field("min").fill("1601")
        self.click("Save activity")
        self.assertEqual(self.js("db.logs[0].min"), 1601)
        self.assertTrue(self.js("!db.running && valid(clone(db))"))
        self.assertFalse(self.js("valid({...db,plan:[{...db.plan[0],min:1601}]})"))

    def test_timer_backup_with_explicit_restore_choice(self):
        timer = self.js("""() => {
            db.running={title:'Journey',cat:'Other',start:Date.now()-60000}
            save()
            return db.running
        }""")
        self.click("Settings")
        self.page.locator("summary").filter(has_text="Backup & restore").click()
        with self.page.expect_download() as event:
            self.click("Export backup")
        raw = event.value.path().read_bytes()
        self.assertEqual(json.loads(raw).get("running"), timer)
        self.assertFalse(self.js("valid({...db,running:{...db.running,start:-5}})"))
        self.assertFalse(self.js("valid({...db,running:{...db.running,title:42}})"))
        self.js("delete db.running")
        self.page.locator("#backup").set_input_files(
            {"name":"timer.daycompass","mimeType":"application/octet-stream","buffer":raw})
        self.click("Replace data from backup")
        self.field("restoreTimer").select_option("resume")
        self.click("Confirm replacement")
        expect(self.page.locator("dialog")).to_be_hidden()
        self.page.reload()
        self.assertEqual(self.js("db.running"), timer)

    def test_nova_stops_proposing_same_activity(self):
        self.click("Nova")
        self.click("Add to tomorrow")
        self.assertIsNone(self.js("propose()"))
        self.assertNotIn("I suggest", self.js("novaAnswer('tomorrow')"))
        self.assertEqual(self.page.locator("[data-act=approve]").count(), 0)

    def test_timer_choice_is_required_and_local_timer_can_be_kept(self):
        self.js("db.running={title:'Keep me',cat:'Other',start:Date.now()-100000};save()")
        self.click("Settings")
        self.page.locator("summary").filter(has_text="Backup & restore").click()
        self.page.locator("#backup").set_input_files({
            "name": "profile.json", "mimeType": "application/json",
            "buffer": self.js("JSON.stringify({...fresh(), name:'Imported'})").encode(),
        })
        self.click("Replace data from backup")
        self.click("Confirm replacement")
        self.assertTrue(self.js("modal.open && !db.name"))
        self.field("restoreTimer").select_option("keep")
        self.click("Confirm replacement")
        expect(self.page.locator("dialog")).to_be_hidden()
        self.assertTrue(self.js("db.running.title==='Keep me' && db.name==='Imported'"))


if __name__ == "__main__":
    unittest.main()

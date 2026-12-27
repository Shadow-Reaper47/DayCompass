"""Real controls with a disposable, fully offline profile and a fixed local clock."""
import os
import unittest
from playwright.sync_api import expect, sync_playwright

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")


class DailyFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        cls.browser = cls.driver.chromium.launch(executable_path="/usr/bin/chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.driver.stop()

    def setUp(self):
        self.p = self.browser.new_page(viewport={"width":360,"height":800},timezone_id="UTC")
        self.p.set_default_timeout(3500)
        self.errors = []
        self.p.on("pageerror", lambda e: self.errors.append(str(e)))
        self.p.clock.set_fixed_time("2027-01-04T08:10:00Z")
        self.p.goto(URL)
        self.p.context.set_offline(True)
        self.click("Skip setup")
        self.el, self.js = self.p.locator, self.p.evaluate

    def tearDown(self):
        self.p.close()
        self.assertEqual(self.errors, [])

    def click(self, label):
        self.p.get_by_role("button", name=label, exact=True).first.click()

    def field(self, name):
        return self.el(f'dialog [name="{name}"]')

    def test_plan_future_and_move_date(self):
        self.click("Next")
        self.click("Plan activity")
        expect(self.field("once")).to_have_value("2027-01-05")
        self.field("title").fill("Library visit")
        self.field("time").fill("09:20")
        expect(self.el("#slotHint")).to_contain_text("Focus time")
        self.click("Find free time")
        expect(self.field("time")).to_have_value("10:00")
        self.click("Save plan")
        self.assertTrue(self.js("!db.logs.length && db.plan.at(-1).once===day && !db.plan.at(-1).adapt"))
        self.click("Calendar")
        self.el('main [data-act=occurrence]').filter(has_text="Library visit").click()
        self.field("once").fill("2027-01-06")
        self.click("Save plan")
        self.assertTrue(self.js("day==='2027-01-06' && db.plan.length===8 && valid(db)"))
        self.assertFalse(self.js("scheduled('2027-01-05').some(r=>r.title==='Library visit')"))
        self.click("Undo")
        self.assertTrue(self.js("day==='2027-01-05' && db.plan.at(-1).once===day && valid(db)"))

    def test_calendar_planning_and_weekday_presets(self):
        self.click("Calendar")
        self.el('.cal-grid [data-cal-date="2027-01-09"]').click()
        self.click("Plan activity")
        expect(self.field("once")).to_have_value("2027-01-09")
        self.click("Close")
        self.click("Timetable")
        self.click("Add routine")
        self.field("title").fill("Call home")
        self.click("Weekends")
        self.click("Save routine")
        self.assertEqual(self.js("db.plan.at(-1).days"),"60")
        self.assertTrue(self.js("valid(db) && !scheduled(today()).some(r=>r.title==='Call home')"))

    def test_planned_log_undo_and_restore_skip(self):
        expect(self.el("#focusPlan")).to_contain_text("Morning walk")
        self.click("Rate & log")
        self.el('[data-act="ratePlan"][data-val="5"]').click()
        self.assertEqual(self.js("[db.logs.length,db.logs[0].routine,db.logs[0].rating,db.logs[0].min]"),[1,"r2",5,30])
        self.click("Undo")
        self.assertEqual(self.js("db.logs.length"),0)
        self.click("Skip today")
        self.assertEqual(self.js("db.moves['r2@'+today()]"),"skip")
        self.click("Restore")
        self.assertTrue(self.js("remaining(today()).some(r=>r.id==='r2')"))
        self.click("Reschedule")
        self.field("time").fill("11:15")
        self.click("Save")
        self.assertEqual(self.js("db.moves['r2@'+today()]"),"11:15")
        self.click("Undo")
        self.assertTrue(self.js("!db.moves['r2@'+today()]"))

    def test_goal_plan_and_log(self):
        self.click("Goals")
        self.click("New goal")
        self.field("title").fill("Piano")
        self.field("min").fill("140")
        self.click("Save goal")
        expect(self.el(".goal-block")).to_contain_text("20m")
        self.click("Plan session")
        expect(self.field("title")).to_have_value("Piano")
        expect(self.field("min")).to_have_value("20")
        expect(self.field("goal")).to_have_value(self.js("db.goals[0].id"))
        self.click("Save plan")
        self.assertEqual(self.js("goalStats(db.goals[0],today()).value"),0)
        self.click("Today")
        self.el('[data-act=record]').filter(has_text="Piano").click()
        self.click("Save activity")
        self.assertEqual(self.js("goalStats(db.goals[0],today()).value"),20)
        self.click("Undo")
        self.assertEqual(self.js("goalStats(db.goals[0],today()).value"),0)

    def test_find_edit_and_repeat_without_private_details(self):
        self.js("""() => {
          db.logs=Array.from({length:50},(_,i)=>({id:'x'+i,date:shift(today(),-i),
            rating:4,title:'Practice '+i,cat:'Study',time:'07:00',min:10,quantity:3,
            notes:i===48?'Private phrase':'',file:{name:'photo.txt',base64:'YQ=='}}))
          persist();draw()
        }""")
        self.click("Find activity")
        expect(self.el("#matchCount")).to_contain_text("50")
        self.assertLessEqual(self.el("dialog [data-act=edit]").count(),20)
        self.click("Show more")
        expect(self.el("#searchEntries [data-act=edit]")).to_have_count(40)
        self.field("filterPeriod").select_option("7")
        expect(self.el("#matchCount")).to_contain_text("7 entries")
        self.field("filterPeriod").select_option("custom")
        self.field("filterFrom").fill("2027-01-03")
        self.field("filterTo").fill("2027-01-01")
        expect(self.el("#matchCount")).to_contain_text("Choose an end date")
        self.field("filterPeriod").select_option("all")
        self.el("#activityQuery").fill("PRIVATE phrase")
        expect(self.el("#matchCount")).to_contain_text("10m")
        self.el("dialog [data-act=edit]").click()
        expect(self.field("title")).to_have_value("Practice 48")
        self.field("min").fill("22")
        self.click("Save activity")
        self.assertEqual(self.js("db.logs[48].min"),22)
        self.click("Find activity")
        self.el("#activityQuery").fill("Practice 48")
        self.click("Log again")
        expect(self.field("date")).to_have_value("2027-01-04")
        expect(self.field("notes")).to_have_value("")
        expect(self.field("min")).to_have_value("22")
        self.click("Save activity")
        self.assertTrue(self.js("db.logs.length===51 && !db.logs.at(-1).file && !db.logs.at(-1).routine && valid(db)"))

    def test_overnight_and_next_day_conflicts(self):
        self.js("""() => {
          db.plan=[{id:'night', title:'Night shift',cat:'Other',time:'23:30',
                    min:90,once:'2027-01-05',days:'2',adapt:false}];
          persist();draw()
        }""")
        self.click("Timetable")
        self.click("Plan activity")
        self.field("once").fill("2027-01-06")
        self.field("time").fill("00:20")
        expect(self.el("#slotHint")).to_contain_text("Night shift")
        self.click("Find free time")
        expect(self.field("time")).to_have_value("01:00")
        self.field("once").fill("2027-01-05")
        self.field("time").fill("23:20")
        expect(self.el("#slotHint")).to_contain_text("No later opening")
        expect(self.el("#slotButton")).to_be_hidden()

    def test_delete_undo_and_invalidation(self):
        self.click("Skip today")
        self.click("Timetable")
        self.el('[data-act=routine][data-val=r2]').click()
        self.click("Delete")
        self.click("Confirm delete")
        self.assertTrue(self.js("!db.moves['r2@'+today()] && !db.plan.some(x=>x.id==='r2')"))
        self.click("Undo")
        self.assertTrue(self.js("db.moves['r2@'+today()]==='skip' && db.plan.some(x=>x.id==='r2')"))
        self.click("Today")
        self.click("Restore")
        expect(self.el("#toast button")).to_be_visible()
        self.click("Make your bed")
        expect(self.el("#toast button")).to_have_count(0)
        self.assertTrue(self.js("valid(db) && !db.moves['r2@'+today()]"))

    def test_reopen_one_time_plan_and_archive(self):
        self.click("Timetable")
        self.click("Plan activity")
        self.field("title").fill("Bike service")
        self.field("once").fill("2027-01-05")
        self.click("Save plan")
        self.p.context.set_offline(False)
        self.p.reload()
        self.p.context.set_offline(True)
        self.click("Timetable")
        plan = self.el("main [data-act=routine]").filter(has_text="Bike service")
        expect(plan).to_be_visible()
        plan.click()
        expect(self.field("once")).to_have_value("2027-01-05")
        self.field("once").fill("2027-01-03")
        self.click("Save plan")
        expect(plan).to_be_hidden()
        self.el("main summary").filter(has_text="Earlier plans (1)").click()
        expect(plan).to_be_visible()
        self.assertTrue(self.js("valid(db) && !scheduled(today()).some(x=>x.title==='Bike service')"))

    def test_quick_log_sends_quantities_to_full_editor(self):
        self.js("""() => {
            db.goals=[{id:"water", title:"Drink water",type:"quantity",min:1,unit:"cups",target:6,period:"daily"}];
            db.plan[2].goal="water"
            persist(); draw()
        }""")
        self.click("Log details")
        expect(self.field("goal")).to_have_value("water")
        expect(self.el("form")).to_contain_text("Quantity · cups")
        self.field("quantity").fill("1.5")
        self.click("Save activity")
        self.assertTrue(self.js("valid(db) && goalStats(db.goals[0],today()).value===1.5"))
        self.click("Undo")
        expect(self.el("#focusPlan")).to_contain_text("Log details")

    def test_sleep_rating_and_tracker_units_change_with_category(self):
        self.click("Log activity")
        self.field("cat").select_option("Sleep")
        expect(self.el("form")).to_contain_text("Sleep quality")
        self.field("cat").select_option("Mood")
        expect(self.field("quantity")).to_have_attribute("max","5")
        self.field("cat").select_option("Water")
        expect(self.el("form")).to_contain_text("Cups")
        expect(self.el("form")).to_contain_text("Usefulness")


if __name__ == "__main__":
    unittest.main(verbosity=2)

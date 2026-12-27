"""Personalization, keyboard-compatible reordering, and analytics in a disposable journal."""
import os
import unittest

from playwright.sync_api import expect, sync_playwright

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")


class Personalization(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        cls.browser = cls.driver.chromium.launch(executable_path="/usr/bin/chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.driver.stop()

    def setUp(self):
        p = self.page = self.browser.new_page(viewport={"width": 360, "height": 780}, timezone_id="UTC")
        p.set_default_timeout(3500)
        self.el, self.js = p.locator, p.evaluate
        self.errors = []
        p.on("pageerror", lambda error: self.errors.append(str(error)))
        p.clock.set_fixed_time("2028-03-05T20:00:00Z")
        p.goto(URL)
        self.click("Skip setup")
        p.context.set_offline(True)

    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors, [])

    def click(self, label):
        self.page.get_by_role("button", name=label, exact=True).first.click()

    def field(self, name):
        return self.el(f'dialog [name="{name}"]')

    def appearance(self):
        self.click("Settings")
        self.el("summary").filter(has_text="Appearance & motion").click()

    def test_dashboard_preferences_reopen_and_reset(self):
        self.click("Customize Today")
        self.click("Move Daily care up")
        self.field("layout").select_option("detailed")
        self.el('[name=cards][value=log]').uncheck()
        self.el("summary").filter(has_text="Quick buttons").click()
        self.el('[name=tools][value=timer]').uncheck()
        self.click("Save dashboard")
        self.assertTrue(self.js("valid(db) && valid(JSON.parse(localStorage.getItem(key)))"))
        self.page.context.set_offline(False)
        self.page.reload()
        self.page.context.set_offline(True)
        expect(self.el(".dashboard")).to_have_attribute("data-layout", "detailed")
        expect(self.el("#tools [data-act=timer]")).to_have_count(0)
        expect(self.el(".daily-numbers")).to_be_visible()
        expect(self.el(".home-panel").first).to_have_attribute("data-panel","care")
        self.click("Next")
        self.assertEqual(self.js("day"),"2028-03-06")
        self.click("Customize Today")
        self.click("Restore defaults")
        self.click("Save dashboard")
        expect(self.el("#tools [data-act=timer]")).to_be_visible()
        expect(self.el(".home-panel").first).to_have_attribute("data-panel","log")

    def test_pointer_reorder_and_cancel(self):
        self.click("Customize Today")
        self.el('[data-name=care] .grip').drag_to(self.el('[data-name=focus]'))
        expect(self.el(".reorder").first).to_have_attribute("data-name", "care")
        self.click("Close")
        self.assertTrue(self.js("!db.dashboard"))
        self.click("Customize Today")
        expect(self.el(".reorder").first).to_have_attribute("data-name", "focus")

    def test_live_theme_cancel_and_performance_mode(self):
        self.appearance()
        old = self.js("getComputedStyle(document.body).backgroundColor")
        self.field("theme").select_option("AMOLED")
        self.field("textSize").select_option("larger")
        expect(self.el("body")).to_have_css("background-color", "rgb(0, 0, 0)")
        expect(self.el("body")).to_have_attribute("data-text","larger")
        self.click("Close")
        expect(self.el("body")).to_have_css("background-color", old)
        expect(self.el("body")).to_have_attribute("data-text","standard")
        self.appearance()
        self.field("lite").check()
        self.field("density").select_option("tight")
        self.field("speed").select_option("slow")
        expect(self.el("#previewMotion")).to_be_disabled()
        self.click("Save settings")
        expect(self.el(".hero .art")).to_have_count(0)
        expect(self.el("body")).to_have_attribute("data-motion","off")
        self.assertTrue(self.js("db.lite && db.density==='tight' && db.speed==='slow' && valid(db)"))

    def test_tour_and_active_stopwatch_override_hidden_buttons(self):
        self.js("""()=>{
          db.dashboard={hidden:["care"],tools:[]};
          db.running={title:"Focus",start:Date.now()-60000,cat:"Focus"};
          persist();draw()
        }""")
        expect(self.el("#tools .running")).to_be_visible()
        expect(self.el('[data-panel=care]')).to_have_count(0)
        self.js("startTour();showLesson(3)")
        expect(self.el('[data-panel=care] .guide-target')).to_be_visible()
        self.click("Skip tour")
        expect(self.el('[data-panel=care]')).to_have_count(0)
        self.assertTrue(self.js("db.dashboard.tools.length===0"))

    def test_trends_category_change_and_leap_year(self):
        self.js("""()=>{
          db.logs=["03-01","03-02","03-03","03-05","02-03","02-29"].map((d,i)=>({
            id:"sample"+i,date:"2028-"+d,time:"08:00",rating:4,title:"Practice",cat:i===1?"Exercise":"Study",min:15
          }));
          persist();draw()
        }""")
        self.click("Week")
        self.click("Explore trends")
        self.field("period").select_option("monthly")
        expect(self.el(".trend-total")).to_contain_text("1h logged")
        expect(self.el(".trend-total")).to_contain_text("45m more")
        expect(self.el("#trendContent")).to_contain_text("3 days")
        self.el('[data-filter=Study]').click()
        expect(self.el(".trend-total")).to_contain_text("45m logged")
        expect(self.el("#trendContent")).to_contain_text("1 day")
        self.click("Earlier period")
        expect(self.el(".trend-days button")).to_have_count(29)
        self.field("category").select_option("")
        self.el('[data-date="2028-02-29"]').click()
        self.assertEqual(self.js("[view,day]"),["Today","2028-02-29"])

    def test_greeting_and_daylight_variants(self):
        self.assertEqual(self.js("[2,9,14,18,22].map(h=>landscape(h).period)"),
                         ["night","morning","afternoon","evening","night"])
        self.assertEqual(self.js("new Set([2,9,14,18].map(h=>landscape(h).art)).size"),4)
        self.assertTrue(self.js("homeOptions({order:['bad','log','log'],tools:['bad']}).order.length===6"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

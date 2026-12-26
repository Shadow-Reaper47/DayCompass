"""Synthetic large-history and accessibility regression; timings are diagnostic, not device FPS."""
import os
import unittest
from playwright.sync_api import sync_playwright, expect

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")

class Performance(unittest.TestCase):
    def test_history_navigation_and_stable_controls(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path="/usr/bin/chromium")
            page = browser.new_page(viewport={"width": 390, "height": 840}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(URL)
            page.get_by_role("button", name="Skip setup").click()
            page.evaluate("""() => {
                db.logs = Array.from({length:1200}, (_, i) => ({
                    id:'bench'+i, title:['Read book','Study maths','Walk outside','Read notes'][i%4],
                    cat:['Study','Study','Exercise','Study'][i%4], date:shift(today(),-Math.floor(i/10)),
                    time:clock(480+(i%10)*30), min:30, rating:1+i%5
                }));
                persist(); draw();
                window.testNav = document.querySelector('nav button');
            }""")
            for name in ("Week","Calendar","Goals","Nova","Today"):
                page.get_by_role("button",name=name,exact=True).click()
                self.assertTrue(page.evaluate("document.querySelector('nav button')===window.testNav"))
                expect(page.locator('nav [aria-current="page"]')).to_have_text(name)
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            timings = page.evaluate("""() => {
                const first = main.firstElementChild, t = performance.now();
                draw();
                return {ms:performance.now()-t, same:first===main.firstElementChild,
                        animation:getComputedStyle(main.firstElementChild).animationName};
            }""")
            self.assertTrue(timings["same"])
            self.assertEqual(timings["animation"],"none")
            print("Synthetic 1200-entry unchanged redraw:",round(timings["ms"],2),"ms")
            self.assertEqual(errors,[])
            browser.close()

if __name__ == "__main__":
    unittest.main()

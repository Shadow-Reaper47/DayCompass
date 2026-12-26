"""Regression coverage for repeated activities and their learned times."""
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path="/usr/bin/chromium")
    page = browser.new_page()
    page.goto(os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/"))
    page.get_by_role("button", name="Skip setup").click()
    page.evaluate("""() => {
      const a = db.plan[1]
      db.plan = [a, {...a, id:'later', time:'15:00'}]
      db.logs = [{...a, id:'entry', date:today(), rating:4, routine:'', time:'14:55'}]
      draw()
    }""")
    def pending():
        return page.evaluate("remaining(today()).map(r => r.id)")

    assert pending() == ['r1'], pending()
    page.evaluate("db.logs[0].time='07:30'")
    assert pending() == ['later']
    page.evaluate("setMove('later@'+today(),'07:30')")
    assert pending() == ['later']
    page.evaluate("db.logs.push({...db.logs[0],id:'explicit',routine:'r1'})")
    assert pending() == []
    page.evaluate("db.logs[0].routine='r1'")
    assert pending() == ['later']
    page.evaluate("""() => {
      db.moves={}
      db.logs=[1,2,3].map(n=>({...db.logs[0],id:'log'+n,date:shift(today(),-n),routine:'',time:'07:45'}))
      draw()
    }""")
    assert page.evaluate("scheduled(today()).map(r=>r.time)") == ['07:45','15:00']
    print('PASS: nearest routine, edits, ties, explicit links and independent adaptation')
    browser.close()

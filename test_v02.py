"""Smoke tests for v0.2. Native bridge calls use explicit test doubles."""
from playwright.sync_api import sync_playwright, expect
import os

url = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")
with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path="/usr/bin/chromium")
    for system, width in (("windows", 1280), ("android", 360)):
        page = browser.new_page(viewport={"width": width, "height": 820})
        page.set_default_timeout(4000)
        errors = []
        page.on("pageerror", lambda e: errors.append(e.stack))
        page.add_init_script("""
            window.calls=[]
            window.chrome.webview={postMessage:s=>calls.push(JSON.parse(s))}
        """ if system == "windows" else """
            window.calls=[]
            window.AndroidBackup={schedule:s=>calls.push(JSON.parse(s)),notificationsEnabled:()=>true,
                stopListening(){},stopSpeaking(){},listen(){},speak(text){calls.push(text)},
                saveAs:(text,name)=>calls.push({text,name}),unlock(){},usageToday:()=>'[]'}
        """)
        page.goto(url)
        page.get_by_role("button", name="Skip setup").click()

        def click(name):
            page.get_by_role("button", name=name, exact=True).first.click()

        def open_section(name):
            page.locator("summary").filter(has_text=name).click()

        def field(name):
            return page.locator("dialog [name="+name+"]")

        def run(js):
            return page.evaluate(js)

        def fit():
            assert run("document.documentElement.scrollWidth<=innerWidth"), page.locator("body").inner_text()
        click("Settings")
        if system == "windows":
            field("hotkey").fill("D")
            field("widget").check()
        open_section("Appearance & motion")
        field("theme").select_option("Pine")
        open_section("Schedule & reminders")
        field("remind").check()
        field("streaks").check()
        field("rewards").check()
        open_section("Tracking categories")
        field("custom").fill("Gardening")
        open_section("Prayer & reflection")
        field("faith").select_option("Muslim")
        field("prayer1").fill("13:10")
        click("Save settings")
        assert run("db.plan.filter(r=>r.prayer).length===5 && db.enabled.includes('Gardening')")
        assert run("getComputedStyle(document.documentElement).colorScheme==='dark'")
        if system == "windows":
            assert run("calls.some(x=>x.type==='settings'&&x.widget&&!x.startup&&x.hotkey==='D'&&!x.usage)")
            click("Toggle sidebar")
            click("Toggle sidebar")
        else:
            assert run("calls.at(-1).reminders.some(x=>x.title==='Dhuhr')")
            assert run("!calls.at(-1).reminders.some(x=>x.title==='Fajr')")
        click("Life log")
        fit()
        page.locator('[data-val="Water"]').first.click()
        field("quantity").fill("3")
        page.locator("#attachment").set_input_files({"name":"note.txt","mimeType":"text/plain","buffer":b"test"})
        click("Save activity")
        expect(page.locator('[data-val="Water"]').first).to_contain_text("3 cups")
        assert run("atob(db.logs[0].file.base64)==='test'")
        click("Today")
        click("Stopwatch")
        field("title").fill("Seedlings")
        field("cat").select_option("Gardening")
        click("Start timer")
        page.reload()
        click("Stopwatch")
        click("Stop & log")
        click("Save activity")
        assert run("!db.running&&db.logs.at(-1).cat==='Gardening'")
        click("Goals")
        click("New goal")
        field("title").fill("Grow plants")
        field("type").select_option("milestones")
        field("steps").fill("Plant seeds\nWater them")
        field("period").select_option("monthly")
        click("Save goal")
        page.locator("[data-step-id]").first.click()
        assert run("goalStats(db.goals[0],day).pct===50")
        click("Calendar")
        for mode in ["Daily", "Weekly", "Monthly"]:
            click(mode)
            fit()
        click("Week")
        fit()
        assert page.locator(".goal-heat button").count()==84
        click("Nova")
        click("How are my goals going?")
        expect(page.locator("#chat")).to_contain_text("50%")
        click("Listen")
        run("nativeAction('voice','Nova what is next?')")
        assert run("messages.length===4")
        click("Add to tomorrow")
        assert run("db.plan.at(-1).once===shift(today(),1)")
        click("Today")
        click("Reminders")
        page.locator("[data-act=reschedule]").first.click()
        field("time").fill("17:45")
        click("Save")
        assert run("Object.values(db.moves).includes('17:45')")
        click("Skip")
        assert run("Object.values(db.moves).includes('skip')")
        click("Today")
        assert run("valid(JSON.parse(JSON.stringify(db)))")
        assert run("!valid({...db,logs:[{...db.logs[0],quantity:-1}]})")
        click("Settings")
        open_section("Profiles & privacy")
        click("Set profile PIN")
        field("pin").fill("1469")
        field("repeat").fill("1469")
        click("Save")
        page.locator("dialog").wait_for(state="hidden")
        run("nativeAction('hide')")
        assert run("locked&&main.innerHTML===''")
        page.keyboard.press("Escape")
        assert run("modal.open")
        field("pin").fill("0000")
        click("Unlock")
        expect(page.locator("[role=alert]")).to_contain_text("Incorrect")
        field("pin").fill("1469")
        click("Unlock")
        page.locator("dialog").wait_for(state="hidden")
        click("Settings")
        open_section("Profiles & privacy")
        click("Manage profiles")
        field("newName").fill("Second")
        with page.expect_navigation():
            click("Create & open")
        assert run("!locked&&db.logs.length===0&&!hasPin()")
        page.get_by_role("button", name="Skip setup").click()
        click("Settings")
        open_section("Profiles & privacy")
        click("Manage profiles")
        field("switch").select_option("main")
        with page.expect_navigation():
            click("Switch profile")
        assert run("locked&&db.logs.length===2")
        assert not errors, errors
        print(system, "PASS: bridge simulation, settings, reminders, themes, trackers, attachments, "
              "stopwatch, milestones, calendar, weekly review, Nova, profiles and lock")
        page.close()
    browser.close()

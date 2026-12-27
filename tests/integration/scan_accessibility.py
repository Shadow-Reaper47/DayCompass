"""Optional axe-core scan. Pass the local path to axe.min.js as the only argument."""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def scan(browser, width, scheme, axe):
    page = browser.new_page(viewport={"width":width, "height":800}, color_scheme=scheme)
    page.add_init_script(path=axe)
    page.goto(os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/"))
    failures = 0

    def check(label):
        nonlocal failures
        violations = page.evaluate("""async () => {
            const report = await axe.run(document, {runOnly:{type:'tag',
                values:['wcag2a','wcag2aa','wcag21aa','wcag22aa','best-practice']}});
            return report.violations.map(rule => [rule.id, rule.nodes.map(n => n.target)]);
        }""")
        print(width, scheme, label, violations or "OK")
        failures += len(violations)

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    check("Setup")
    click("Skip setup")
    for name in ("Today", "Timetable", "Calendar", "Week", "Goals", "Nova"):
        click(name)
        check(name)
    click("Today")
    click("Week")
    click("Explore trends")
    check("Explore trends")
    click("Close")
    click("Today")
    for name in ("Quick actions", "Customize Today", "Plan activity", "Find activity", "Rate & log", "Reschedule"):
        click(name)
        check(name)
        click("Close")
    click("Log activity")
    check("Log activity")
    click("Close")
    click("Settings")
    page.evaluate("document.querySelectorAll('details').forEach(section=>section.open=true)")
    check("Settings")
    page.close()
    return failures


if __name__ == "__main__":
    axe_path = Path(sys.argv[1]).resolve(strict=True)
    with sync_playwright() as driver:
        chromium = driver.chromium.launch(executable_path="/usr/bin/chromium")
        problems = sum(scan(chromium, width, scheme, axe_path)
                       for width, scheme in [(360, "dark"), (1280, "light")])
        chromium.close()
    sys.exit(1 if problems else 0)

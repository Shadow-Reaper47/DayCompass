"""Recovery regression on the actual embedded app, using isolated browser profiles."""
import os
import json
import unittest
from playwright.sync_api import sync_playwright, expect

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")

class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path="/usr/bin/chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.page = self.browser.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(URL)
        self.page.get_by_role("button", name="Skip setup").click()
        self.backup = self.page.evaluate("JSON.stringify({...fresh(),name:'Recovered'})")

    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors, [])

    def corrupt(self, raw):
        self.page.evaluate("(raw) => localStorage.setItem(key,raw)", raw)
        self.page.reload()
        expect(self.page.get_by_role("heading", name="Recover your profile")).to_be_visible()
        self.assertEqual(self.page.evaluate("localStorage.getItem(key)"),raw)
        self.assertFalse(self.page.evaluate("persist()"))
        self.assertEqual(self.page.evaluate("localStorage.getItem(key)"),raw)

    def test_export_and_restore(self):
        self.corrupt("{bad")
        with self.page.expect_download() as event:
            self.page.get_by_role("button", name="Export damaged profile").click()
        self.assertEqual(event.value.path().read_text(), "{bad")
        self.page.locator("#recoverySource").select_option("file")
        self.page.locator("#recoveryFile").set_input_files(dict(name="backup.json",mimeType="application/json",buffer=self.backup.encode()))
        self.page.locator("#recoverProfile").click()
        expect(self.page.locator("#recoveryMessage")).to_contain_text("Confirm")
        self.page.locator("#recoveryConfirm").check()
        with self.page.expect_navigation():
            self.page.locator("#recoverProfile").click()
        self.assertEqual(self.page.evaluate("db.name"), "Recovered")
        self.assertTrue(self.page.evaluate("Object.keys(localStorage).some(k=>k.startsWith(key+'.damaged.') && localStorage.getItem(k)==='{bad')"))

    def test_invalid_profile_cannot_overwrite(self):
        self.corrupt('{"name":42}')
        self.page.locator("#recoverySource").select_option("file")
        self.page.locator("#recoveryFile").set_input_files(dict(name="bad.json",mimeType="application/json",buffer=b'null'))
        self.page.locator("#recoveryConfirm").check()
        self.page.locator("#recoverProfile").click()
        expect(self.page.locator("#recoveryMessage")).to_contain_text("could not be completed")
        self.assertEqual(self.page.evaluate("localStorage.getItem(key)"),'{"name":42}')

    def test_damaged_pin_fails_closed(self):
        self.page.evaluate("""() => {
          db.name="Private example"; persist(); localStorage.setItem(pinKey(),"{bad");
        }""")
        self.page.reload()
        expect(self.page.get_by_text("Profile stays locked")).to_be_visible()
        self.page.keyboard.press("Escape")
        self.assertTrue(self.page.evaluate("locked && modal.open && !main.innerHTML"))
        self.assertFalse("Private example" in self.page.locator("body").inner_text())
        self.assertEqual(self.page.evaluate("localStorage.getItem(pinKey())"), "{bad")

    def test_corrupt_directory_recovers_names_without_dropping_lock(self):
        self.page.evaluate("""async () => {
          const salt=id(),hash=await digest("1212",salt);
          localStorage.setItem(pinKey(),JSON.stringify({salt,hash}));
          localStorage.setItem("profile.123-456",JSON.stringify(fresh()));
          localStorage.setItem("profiles","{bad");
        }""")
        self.page.reload()
        expect(self.page.get_by_role("button",name="Unlock")).to_be_visible()
        self.assertTrue(self.page.evaluate("locked && !!profiles()['123-456']"))
        self.page.fill('dialog [name=pin]', '1212')
        self.page.get_by_role("button",name="Unlock").click()
        expect(self.page.locator("dialog")).to_be_hidden()
        self.assertEqual(self.page.evaluate("localStorage.getItem('profiles')"),"{bad")

    def test_invalid_schedule_fields_rejected(self):
        for data in [{"quietFrom":"incorrect"}, {"quietTo":"24:00"}, {"moves":[]}, {"moves":False}]:
            self.assertFalse(self.page.evaluate("v=>valid({...fresh(),...v})", data))

    def test_locked_profile_requires_pin(self):
        self.page.evaluate("""async () => {
            const salt=id(), hash=await digest('4521',salt);
            localStorage.setItem(pinKey(),JSON.stringify({salt,hash}));
            localStorage.setItem(key,'{bad');
        }""")
        self.page.reload()
        expect(self.page.get_by_role("button", name="Unlock")).to_be_visible()
        expect(self.page.locator("#exportDamaged")).to_have_count(0)
        self.page.locator('dialog [name="pin"]').fill("4521")
        self.page.get_by_role("button",name="Unlock").click()
        expect(self.page.get_by_role("heading",name="Recover your profile")).to_be_visible()
        self.assertEqual(self.page.evaluate("localStorage.getItem(key)"),"{bad")

if __name__ == "__main__":
    unittest.main()

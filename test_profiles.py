"""Deletion uses isolated browser storage and synthetic data only."""
import json
import os
import unittest

from playwright.sync_api import expect, sync_playwright

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")


class ProfileDeletion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        cls.browser = cls.driver.chromium.launch(executable_path="/usr/bin/chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.driver.stop()

    def setUp(self):
        self.page = self.browser.new_page(viewport={"width": 360, "height": 740})
        self.page.set_default_timeout(5000)
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.js = self.page.evaluate
        self.el = self.page.locator
        self.page.goto(URL)
        self.click("Skip setup")
        self.js("""async () => {
            db.name = 'Example';
            db.goals = [{id:'one',title:'Read',min:120}];
            if (!persist()) throw Error('Fixture failed');
            localStorage.setItem(key+'.damaged.111', 'bad');
            const storage = await snapshotStore();
            const tx = storage.transaction('copies','readwrite');
            const copies = tx.objectStore('copies');
            for (const k of [key, 'profile.222'])
                for (const suffix of ['', '.previous']) copies.put({date:today(),json:k}, k+suffix);
            await new Promise((resolve,reject)=>{tx.oncomplete=resolve;tx.onabort=reject});
            storage.close();
        }""")

    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).first.click()

    def manage(self):
        self.click("Settings")
        self.el("summary").filter(has_text="Profiles & privacy").click()
        self.click("Manage profiles")

    def confirm(self):
        self.el('[name="confirmRemoval"]').check()
        with self.page.expect_navigation():
            self.click("Permanently delete")

    def copies(self):
        return self.js("""async () => {
            const storage=await snapshotStore();
            const req=storage.transaction('copies').objectStore('copies').getAllKeys();
            storage.close();
            return new Promise(resolve=>req.onsuccess=()=>resolve(req.result));
        }""")

    def test_backup_cancel_and_last_profile(self):
        self.manage()
        self.click("Delete profile")
        self.click("Permanently delete")
        self.assertTrue(self.js("!!localStorage.getItem(key)"))
        with self.page.expect_download() as event:
            self.click("Export backup")
        data = json.loads(event.value.path().read_text())
        self.assertTrue(event.value.suggested_filename.endswith(".daycompass"))
        self.assertEqual(data["goals"][0]["title"], "Read")
        self.assertTrue(self.js("data=>valid(data)", data))
        self.click("Cancel")
        self.assertEqual(len(self.copies()), 4)
        self.click("Delete profile")
        self.confirm()
        expect(self.el("#setup-title")).to_be_visible()
        self.assertTrue(self.js("""!localStorage.getItem(key) && !localStorage.getItem(setupKey()) &&
            !localStorage.getItem(key+'.damaged.111') && db.name==='' && !db.goals.length"""))
        self.assertEqual(self.copies(), ["profile.222", "profile.222.previous"])

    def test_pin_required_and_main_does_not_reappear(self):
        self.page.set_viewport_size({"width": 1280, "height": 800})
        self.js("""async () => {
            const salt=id(), hash=await digest('0123',salt);
            localStorage.setItem(pinKey(), JSON.stringify({salt,hash,bio:true}));
            localStorage.setItem('profiles',JSON.stringify({main:'Personal',222:'Work'}));
            localStorage.setItem('profile.222',JSON.stringify({...fresh(),name:'Survivor'}));
            localStorage.setItem('profile.222.damaged.1','keep');
        }""")
        self.manage()
        self.el('[name=switch]').select_option("222")
        expect(self.el('[data-act=deleteProfile]')).to_be_disabled()
        self.el('[name=switch]').select_option("main")
        self.click("Delete profile")
        self.el('[name=confirmRemoval]').check()
        self.el('[name=pin]').fill("0000")
        self.click("Permanently delete")
        expect(self.el("dialog [role=alert]")).to_contain_text("Incorrect PIN")
        self.assertEqual(len(self.copies()), 4)
        self.assertTrue(self.js("hasPin() && !!localStorage.getItem(key)"))
        self.el('[name=pin]').fill("0123")
        self.confirm()
        self.assertTrue(self.js("""profile==='222' && db.name==='Survivor' && !profiles().main &&
            !localStorage.getItem('lock.main') && !localStorage.getItem('daycompass.1') &&
            localStorage.getItem('profile.222.damaged.1')==='keep'"""))
        self.assertEqual(self.copies(), ["profile.222", "profile.222.previous"])
        self.page.reload()
        self.assertEqual(self.js("profiles()"), {"222": "Work"})
        self.manage()
        self.click("Delete profile")
        self.confirm()
        expect(self.el("#setup-title")).to_be_visible()
        self.assertEqual(self.copies(), [])
        self.assertEqual(self.js("profiles()"), {"main": "Personal"})

    def test_android_secondary_profile_and_locked_survivor(self):
        self.page.add_init_script("""window.AndroidBackup={
          schedule:s=>sessionStorage.setItem('scheduled',s), stopListening(){}, stopSpeaking(){},
          saveAs:(s,n)=>sessionStorage.setItem('export',s)}""")
        self.js("""async () => {
            const salt=id(), hash=await digest('1234',salt);
            localStorage.setItem(pinKey(), JSON.stringify({salt,hash}));
            localStorage.setItem('profiles',JSON.stringify({main:'Personal',222:'<Work>'}));
            localStorage.setItem('profile.222',JSON.stringify({...fresh(),name:'Planner 2'}));
            localStorage.setItem('activeProfile','222');
        }""")
        self.page.reload()
        self.manage()
        self.click("Delete profile")
        expect(self.el("dialog")).to_contain_text("<Work>")
        self.click("Export backup")
        self.assertEqual(self.js("JSON.parse(sessionStorage.export).name"), "Planner 2")
        self.confirm()
        expect(self.page.get_by_role("button", name="Unlock", exact=True)).to_be_visible()
        self.assertTrue(self.js("""locked && profile==='main' && hasPin() && !profiles()['222'] &&
            !localStorage.getItem('profile.222') && JSON.parse(sessionStorage.scheduled).profile==='main'"""))
        self.assertEqual(self.copies(), ["daycompass.1", "daycompass.1.previous"])

    def test_lock_during_verification_cancels_removal(self):
        self.js("""async () => {
            const salt=id(), hash=await digest('0123',salt);
            localStorage.setItem(pinKey(), JSON.stringify({salt,hash}));
        }""")
        self.manage()
        self.click("Delete profile")
        self.el('[name=pin]').fill("0123")
        self.el('[name=confirmRemoval]').check()
        # Delay PIN verification so app backgrounding can be reproduced deterministically.
        self.js("""() => {
            checkPin = () => new Promise(resolve=>window.verified=resolve);
            form.requestSubmit();
            nativeAction('hide');
            verified(true);
        }""")
        expect(self.page.get_by_role("button", name="Unlock", exact=True)).to_be_visible()
        self.assertTrue(self.js("locked && hasPin() && !!localStorage.getItem(key)"))
        self.assertEqual(len(self.copies()), 4)

    def test_cancel_with_escape_and_similar_profile_ids(self):
        self.js("""() => {
            localStorage.setItem('profiles', JSON.stringify({main:'Personal',22:'Work',222:'Work'}));
            localStorage.setItem('profile.22',JSON.stringify({...fresh(),name:'delete'}));
            localStorage.setItem('profile.222',JSON.stringify({...fresh(),name:'keep'}));
            localStorage.setItem('profile.222.damaged.5','keep');
            localStorage.setItem('activeProfile','22');
        }""")
        self.page.reload()
        self.manage()
        self.click("Delete profile")
        self.el('[name=confirmRemoval]').check()
        self.page.keyboard.press("Escape")
        expect(self.el("dialog")).to_be_hidden()
        self.assertTrue(self.js("!!localStorage.getItem('profile.22')"))
        self.manage()
        self.click("Delete profile")
        self.confirm()
        self.assertTrue(self.js("""profile==='main' && !profiles()['22'] && profiles()['222']==='Work' &&
            JSON.parse(localStorage.getItem('profile.222')).name==='keep' &&
            localStorage.getItem('profile.222.damaged.5')==='keep'"""))
        self.assertEqual(len(self.copies()), 4)

    def test_recovery_storage_error_preserves_profile(self):
        self.manage()
        self.click("Delete profile")
        before = self.js("JSON.stringify(localStorage)")
        self.js("snapshotStore=async()=>{throw Error('unavailable')}; true")
        self.el('[name=confirmRemoval]').check()
        self.click("Permanently delete")
        expect(self.el("dialog [role=alert]")).to_contain_text("Couldn’t delete")
        self.assertEqual(self.js("JSON.stringify(localStorage)"), before)


if __name__ == "__main__":
    unittest.main()

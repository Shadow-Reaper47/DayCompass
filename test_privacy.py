"""Privacy contract tests; no external network requests or real user data."""
import os
import unittest
from playwright.sync_api import sync_playwright, expect

URL = os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/")

class Privacy(unittest.TestCase):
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
        self.requests = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.route("https://**/*", self.mock)
        self.page.goto(URL)
        self.click("Skip setup")
        self.page.evaluate("""() => {
            db.name='PRIVATE_NAME';
            db.goals=[{id:'g1',title:'Synthetic goal',min:60}];
            db.logs=[{id:'log1',title:'PRIVATE_LOG',notes:'PRIVATE_NOTE',cat:'Study',time:'08:00',date:today(),min:30,rating:3}];
            persist();
        }""")
        self.click("Settings")
        self.page.get_by_text("Personalize with AI or search").click()
        self.field("matters").fill("Synthetic priorities")
        self.field("endpoint").fill("https://provider.invalid/v1/chat/completions")
        self.field("model").fill("test-model")
        self.field("token").fill("synthetic-token")
        self.response = {"choices":[{"message":{"content":"Synthetic suggestion"}}]}

    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors, [])

    def mock(self, route):
        self.requests.append(route.request)
        route.fulfill(json=self.response,headers={"Access-Control-Allow-Origin":"*"})

    def click(self, name):
        self.page.get_by_role("button",name=name,exact=True).first.click()

    def field(self,name):
        return self.page.locator(f'dialog [name="{name}"]')

    def generate(self):
        self.click("Generate suggestions")

    def test_no_consent_no_request_and_edit_revokes_consent(self):
        self.generate()
        expect(self.page.locator("#advice")).to_contain_text("Confirm the data-sharing checkbox")
        self.assertEqual(len(self.requests),0)
        self.field("providerConsent").check()
        self.field("endpoint").fill("https://other.invalid/v1/chat/completions")
        expect(self.field("providerConsent")).not_to_be_checked()
        self.generate()
        expect(self.page.locator("#advice")).to_contain_text("Confirm the data-sharing checkbox")
        self.assertEqual(len(self.requests),0)

    def test_payload_minimization_and_one_time_consent(self):
        self.field("providerConsent").check()
        self.generate()
        expect(self.page.locator("#advice")).to_have_text("Synthetic suggestion")
        self.assertEqual(len(self.requests),1)
        request=self.requests[0]
        self.assertNotIn("referer", request.headers)
        body=request.post_data_json
        self.assertEqual(set(body),{"model","messages"})
        self.assertEqual(body["model"],"test-model")
        self.assertIn("Synthetic priorities",str(body))
        self.assertIn("Synthetic goal",str(body))
        for private in ("PRIVATE_NAME","PRIVATE_LOG","PRIVATE_NOTE","synthetic-token"):
            self.assertNotIn(private,str(body))
        self.assertEqual(request.headers.get("authorization"),"Bearer synthetic-token")
        expect(self.field("token")).to_have_value("")
        expect(self.field("providerConsent")).not_to_be_checked()
        self.generate()
        expect(self.page.locator("#advice")).to_contain_text("Confirm the data-sharing checkbox")
        self.assertEqual(len(self.requests),1)
        self.click("Save settings")
        self.assertFalse(self.page.evaluate("JSON.stringify(localStorage).includes('synthetic-token')"))

    def delayed_request(self):
        self.page.evaluate("""() => {
          window.fetch = (url, opts) => new Promise((resolve, reject) => {
            window.submitted = opts.signal;
            opts.signal.addEventListener("abort", () => {
              document.body.dataset.requestAborted = "yes";
              reject(new Error("aborted"));
            });
          });
        }""")
        self.field("providerConsent").check()
        self.generate()

    def test_close_cancels_pending_request(self):
        self.delayed_request()
        self.click("Close")
        # Wait for the actual abort event without eval under the app's CSP.
        expect(self.page.locator("body")).to_have_attribute("data-request-aborted", "yes", timeout=3000)
        self.assertTrue(self.page.evaluate("window.submitted.aborted"))
        self.assertNotIn("synthetic-token", self.page.evaluate("JSON.stringify(localStorage)"))

    def test_edit_cancels_pending_request(self):
        self.delayed_request()
        self.field("matters").fill("Updated priorities")
        self.assertTrue(self.page.evaluate("window.submitted.aborted"))
        expect(self.page.locator("#advice")).to_be_empty()
        expect(self.field("providerConsent")).not_to_be_checked()

    def test_provider_timeout(self):
        self.page.evaluate("""() => {
          const later = window.setTimeout;
          window.setTimeout=(fn,ms,...args) => later(fn,ms===45000 ? 10 : ms,...args);
        }""")
        self.delayed_request()
        expect(self.page.locator("#advice")).to_contain_text("Offline guidance remains active")
        self.assertTrue(self.page.evaluate("window.submitted.aborted"))

    def test_large_provider_reply_is_discarded(self):
        self.response = {"choices":[{"message":{"content":"x" * 270000}}]}
        self.field("providerConsent").check()
        self.generate()
        expect(self.page.locator("#advice")).to_contain_text("Offline guidance remains active")
        self.assertEqual(len(self.requests), 1)
        self.assertFalse(self.page.evaluate("!!document.querySelector('#advice').dataset.ready"))

    def test_invalid_response_falls_back(self):
        self.response={"unexpected":"response"}
        self.field("providerConsent").check()
        self.generate()
        expect(self.page.locator("#advice")).to_contain_text("Offline guidance remains active")
        self.click("Close")
        self.click("Nova")
        self.click("How are my goals going?")
        expect(self.page.locator("#chat")).to_contain_text("Synthetic goal")

    def test_untrusted_http_and_url_credentials_rejected(self):
        for endpoint in ("http://provider.invalid/v1/chat/completions",
                         "https://user:password@provider.invalid/v1/chat/completions"):
            self.field("endpoint").fill(endpoint)
            self.field("providerConsent").check()
            self.generate()
            expect(self.page.locator("#advice")).to_contain_text("Provider unavailable")
        self.assertEqual(len(self.requests),0)

if __name__ == "__main__":
    unittest.main()

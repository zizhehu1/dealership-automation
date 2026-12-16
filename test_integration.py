import unittest

from playwright.sync_api import sync_playwright, TimeoutError
from live_submission import snapshot
from confirmation import classify_confirmation


class TestIntegration(unittest.TestCase):

    def setUp(self):
        self.p = sync_playwright().start()
        self.browser = self.p.chromium.launch(headless=True)
        self.page = self.browser.new_page()

    def tearDown(self):
        self.browser.close()
        self.p.stop()

    def test_blocked_button(self):

        self.page.set_content("""
            <button id="submit" onclick="window.clicked = true">
                Submit
            </button>

            <div style="position:fixed; inset:0;
                        z-index:9999; background:white">
                Cookie preferences
            </div>
        """)

        with self.assertRaises(TimeoutError):
            self.page.locator("#submit").click(
                trial=True, timeout=1000
            )

        self.assertFalse(
            self.page.evaluate("Boolean(window.clicked)")
        )

    def test_dynamic_iframe_replacement(self):

        def mock_response(route):
            url = route.request.url

            if url == "https://fixture.test/":
                html = '<iframe src="/form"></iframe>'
            elif url == "https://fixture.test/form":
                html = "<p>Request Pricing Details</p>"
            elif url == "https://fixture.test/form?done=1":
                html = "<p>Your inquiry has been received.</p>"
            else:
                route.abort()
                return

            route.fulfill(
                status=200,
                content_type="text/html",
                body=html
            )

        self.page.route("**/*", mock_response)
        self.page.goto("https://fixture.test/")

        frame = self.page.frame(
            url="https://fixture.test/form"
        )

        self.assertIsNotNone(frame)

        before = snapshot(
            self.page, frame, {"fixture.test"}
        )

        self.page.evaluate("""
            () => {
                document.querySelector("iframe").remove();

                const iframe = document.createElement("iframe");
                iframe.src = "/form?done=1";
                document.body.appendChild(iframe);
            }
        """)

        self.page.frame_locator("iframe").get_by_text(
            "Your inquiry has been received."
        ).wait_for()

        after = snapshot(
            self.page, frame, {"fixture.test"}
        )

        self.assertEqual(
            classify_confirmation(200, before, after),
            "CONFIRMED"
        )

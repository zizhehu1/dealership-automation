import unittest

from playwright.sync_api import sync_playwright
from fill import fill_test_form, TEST_DATA


class TestFieldMapping(unittest.TestCase):

    def test_numeric_ids_and_zip(self):

        with sync_playwright() as p:

            browser = p.chromium.launch(headless=True)

            try:
                page = browser.new_page()
                page.goto("http://127.0.0.1:8000/")

                page.set_content("""
                    <form>
                        <label for="input_1">First Name</label>
                        <input id="input_1">

                        <label for="input_2">Last Name</label>
                        <input id="input_2">

                        <label for="input_3">Email</label>
                        <input id="input_3" type="email">

                        <label for="input_4">Phone</label>
                        <input id="input_4" type="tel">

                        <label for="zip">Zip</label>
                        <input id="zip" name="zip">

                        <label>
                            Marketing consent
                            <input id="consent" type="checkbox">
                        </label>
                    </form>
                """)

                fill_test_form(page.locator("form"))

                mapping = {
                    "input_1": "first_name",
                    "input_2": "last_name",
                    "input_3": "email",
                    "input_4": "phone",
                    "zip": "zip"
                }

                for field_id, category in mapping.items():

                    self.assertEqual(
                        page.locator(
                            f"#{field_id}"
                        ).input_value(),
                        TEST_DATA[category]
                    )

                self.assertFalse(
                    page.locator("#consent").is_checked()
                )

            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()

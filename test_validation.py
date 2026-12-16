import unittest
from playwright.sync_api import sync_playwright
from validation import validate_form


class TestValidation(unittest.TestCase):

    def test_required_fields(self):

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            try:
                page = browser.new_page()

                page.set_content("""
                    <form>
                        <input name="zip" required
                               pattern="[0-9]{5}">

                        <select name="contact" required>
                            <option value="">Select</option>
                            <option value="email">Email</option>
                        </select>

                        <input type="checkbox" name="marketing">
                    </form>
                """)

                form = page.locator("form")

                self.assertEqual(len(validate_form(form)), 2)

                page.locator('[name="zip"]').fill("12345")
                page.locator("select").select_option("email")

                self.assertEqual(validate_form(form), [])

                self.assertFalse(
                    page.locator('[name="marketing"]').is_checked()
                )

            finally:
                browser.close()

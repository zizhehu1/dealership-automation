from playwright.sync_api import sync_playwright
from modal import open_inquiry_form


def test_submission():

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        try:

            page.goto("http://127.0.0.1:8000")

            form = open_inquiry_form(page, [])

            if form is None:
                print("FAILED: Form not found.")
                return

            # Local synthetic test data only
            form.locator('[name="firstName"]').fill("Test")
            form.locator('[name="lastName"]').fill("Lead")
            form.locator('[name="email"]').fill(
                "test@example.com"
            )
            form.locator('[name="phone"]').fill(
                "202-555-0100"
            )

            print("All fields filled.")

            with page.expect_response(
                lambda r:
                    r.url == "http://127.0.0.1:8000/submit"
                    and r.request.method == "POST"
            ) as response_info:

                form.get_by_role(
                    "button", name="Submit", exact=True
                ).click()

            response = response_info.value

            print(f"Submission HTTP status: {response.status}")

            if response.status >= 400:
                print("FAILED: Server rejected submission.")
                return

            confirmation = page.frame_locator(
                "iframe"
            ).get_by_text(
                "Your inquiry has been received.",
                exact=True
            )

            confirmation.wait_for(
                state="visible",
                timeout=10000
            )

            print("CONFIRMED: Local test inquiry received.")

        except Exception as error:

            print(f"UNCONFIRMED: {error}")

        finally:

            browser.close()


if __name__ == "__main__":

    test_submission()

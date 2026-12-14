from playwright.sync_api import TimeoutError

from fill import fill_test_form
from confirmation import classify_confirmation


LOCAL_ORIGIN = "http://127.0.0.1:8000"
LOCAL_ENDPOINT = LOCAL_ORIGIN + "/submit"


def submit_local_inquiry(page, form):

    # Restrict submission tests to the local fixture
    origin = form.evaluate("e => location.origin")

    if origin != LOCAL_ORIGIN:
        return "BLOCKED"

    if not page.url.startswith(LOCAL_ORIGIN + "/"):
        return "BLOCKED"

    action = form.evaluate("e => e.action")
    method = form.evaluate("e => e.method")

    if action != LOCAL_ENDPOINT or method.lower() != "post":
        return "BLOCKED"

    frame = page.frame(url=LOCAL_ORIGIN + "/form")

    if frame is None:
        return "FAILED"

    try:
        fill_test_form(form)

        before = frame.locator("body").inner_text()

        print("Submitting local test inquiry...")

        with page.expect_response(
            lambda r:
                r.url == LOCAL_ENDPOINT
                and r.request.method == "POST",
            timeout=10000
        ) as response_info:

            form.get_by_role(
                "button",
                name="Submit",
                exact=True
            ).click()

        response = response_info.value

        status = response.status

        print(f"Submission HTTP status: {status}")

        if status >= 400:
            return classify_confirmation(status, before, "")

        frame.wait_for_url(
            LOCAL_ENDPOINT,
            timeout=10000
        )

        after = frame.locator("body").inner_text(
            timeout=5000
        )

        result = classify_confirmation(
            status,
            before,
            after
        )

        return result

    except TimeoutError as error:

        print(f"Timeout: {error}")
        return "UNCONFIRMED"

    except Exception as error:

        print(f"Submission error: {error}")
        return "FAILED"

import argparse
import time

from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

from inventory import find_inventory
from vehicle import find_vehicle, extract_vin
from form import inspect_forms
from modal import open_inquiry_form
from submission import submit_local_inquiry
from live_submission import submit_live, live_allowed


EXIT_CODES = {
    "CONFIRMED": 0,
    "NAVIGATION_ONLY": 0,
    "FAILED": 1,
    "INVALID_URL": 2,
    "BLOCKED": 3,
    "UNCONFIRMED": 4
}

LOCAL_ORIGIN = "http://127.0.0.1:8000"


def valid_url(url):

    try:
        parsed = urlparse(url)

        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.hostname)
            and not any(c.isspace() for c in url)
        )

    except ValueError:
        return False


def check_response(response):

    if response is None:
        return None

    if response.status in (401, 403, 429):

        print(f"HTTP access restriction: {response.status}")
        return "BLOCKED"

    if response.status >= 400:

        print(f"HTTP error: {response.status}")
        return "FAILED"

    return None


def run(url, headless=False, submit=False):

    if not valid_url(url):
        print("Invalid homepage URL.")
        return "INVALID_URL"

    if submit and not live_allowed(url):
        print("Website not supported for live testing.")
        return "BLOCKED"

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()

        try:

            print(f"Opening homepage: {url}")

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            print(f"Homepage title: {page.title()}")

            error = check_response(response)

            if error:
                return error

            inventory_url = find_inventory(page)

            if not inventory_url:

                print("FAILED: Inventory not found.")
                return "FAILED"

            print(f"Selected inventory: {inventory_url}")

            response = page.goto(
                inventory_url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            error = check_response(response)

            if error:
                return error

            print(f"Inventory title: {page.title()}")

            vehicle_url = find_vehicle(page)

            if not vehicle_url:

                print("FAILED: Vehicle not found.")
                return "FAILED"

            print(f"Selected vehicle: {vehicle_url}")

            response = page.goto(
                vehicle_url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            error = check_response(response)

            if error:
                return error

            print(f"Vehicle title: {page.title()}")
            print(f"Vehicle URL: {page.url}")

            vin = (
                extract_vin(page.url)
                or extract_vin(page.title())
            )

            print(f"Vehicle VIN: {vin}")

            page.wait_for_timeout(3000)

            candidates = inspect_forms(page)

            audit = {}
            form = open_inquiry_form(
                page, candidates, audit=audit
            )

            if form is None:

                print("FAILED: Inquiry form not verified.")
                return "FAILED"

            print("FORM OPENED SUCCESSFULLY.")

            # Submission is restricted to the local fixture.
            if (
                url.startswith(LOCAL_ORIGIN + "/")
                and page.url.startswith(LOCAL_ORIGIN + "/")
            ):

                return submit_local_inquiry(page, form)

            if submit:
                return submit_live(
                    page, form, url, audit
                )

            return "NAVIGATION_ONLY"

        except Exception as error:

            print(f"FAILED: {error}")
            return "FAILED"

        finally:

            browser.close()


def main():

    parser = argparse.ArgumentParser(
        description="Deterministic dealership automation tool"
    )

    parser.add_argument(
        "--url",
        required=True,
        help="Dealership homepage URL"
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run without a visible browser window"
    )

    parser.add_argument(
        "--submit",
        action="store_true",
        help="Submit an authorized live test inquiry"
    )

    args = parser.parse_args()

    start = time.monotonic()

    try:
        result = run(args.url, args.headless, args.submit)

    except Exception as error:
        print(f"FAILED: {error}")
        result = "FAILED"

    elapsed = time.monotonic() - start

    print(f"\nRuntime: {elapsed:.2f} seconds")
    print(f"FINAL RESULT: {result}")

    return EXIT_CODES.get(result, 1)


if __name__ == "__main__":
    raise SystemExit(main())

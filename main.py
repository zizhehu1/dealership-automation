import argparse
from submission import submit_local_inquiry
from form import inspect_forms
from modal import open_inquiry_form

from playwright.sync_api import sync_playwright

from inventory import find_inventory
from vehicle import find_vehicle, extract_vin


def run(url):

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        try:

            print(f"Opening homepage: {url}")

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            print(f"Homepage title: {page.title()}")

            if response and response.status >= 400:
                result = (
                    "BLOCKED"
                    if response.status in (401, 403, 429)
                    else "FAILED"
                )
                print(f"FINAL RESULT: {result} | HTTP {response.status}")
                return

            inventory_url = find_inventory(page)

            if not inventory_url:
                print("FAILED: Inventory not found.")
                return

            print(f"\nSelected inventory: {inventory_url}")

            response = page.goto(
                inventory_url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if response and response.status >= 400:
                result = (
                    "BLOCKED"
                    if response.status in (401, 403, 429)
                    else "FAILED"
                )
                print(f"FINAL RESULT: {result} | HTTP {response.status}")
                return

            print(f"Inventory title: {page.title()}")

            # Find a vehicle detail page
            vehicle_url = find_vehicle(page)

            if not vehicle_url:
                print("FAILED: Vehicle not found.")
                return

            print(f"\nSelected vehicle: {vehicle_url}")

            response = page.goto(
                vehicle_url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if response and response.status >= 400:
                result = (
                    "BLOCKED"
                    if response.status in (401, 403, 429)
                    else "FAILED"
                )
                print(f"FINAL RESULT: {result} | HTTP {response.status}")
                return

            print(f"Vehicle title: {page.title()}")
            print(f"Vehicle URL: {page.url}")
            vin = extract_vin(page.url) or extract_vin(page.title())
            print(f"Vehicle VIN: {vin}")

            print("Vehicle candidate opened.")
            page.wait_for_timeout(3000)
            candidates = inspect_forms(page)
            form = open_inquiry_form(page, candidates)
            if form is not None:
                print("FORM OPENED SUCCESSFULLY.")

                if page.url.startswith(
                    "http://127.0.0.1:8000/"
                ):

                    result = submit_local_inquiry(page, form)

                    print(f"FINAL RESULT: {result}")

                else:

                    print("FINAL RESULT: NAVIGATION_ONLY")


        except Exception as error:

            print(f"FAILED: {error}")

        finally:

            browser.close()


def main():

    parser = argparse.ArgumentParser(
        description="Dealership automation tool"
    )

    parser.add_argument(
        "--url",
        required=True,
        help="Dealership homepage URL"
    )

    args = parser.parse_args()

    run(args.url)


if __name__ == "__main__":
    main()


import argparse
from playwright.sync_api import sync_playwright
from inventory import find_inventory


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

            print(f"Title: {page.title()}")

            if response:
                print(f"HTTP status: {response.status}")

            if response and response.status >= 400:
                print("FAILED: Homepage access error.")
                return

            # Find the new vehicle inventory page
            inventory_url = find_inventory(page)

            if inventory_url is None:

                print("FAILED: Inventory page not found.")
                return

            print(f"\nSelected inventory: {inventory_url}")

            # Open the inventory page
            response = page.goto(
                inventory_url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            print(f"Inventory title: {page.title()}")
            print(f"Inventory URL: {page.url}")

            if response:

                print(f"HTTP status: {response.status}")

                if response.status >= 400:
                    print("FAILED: Inventory access error.")
                    return

            print("Inventory candidate opened.")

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


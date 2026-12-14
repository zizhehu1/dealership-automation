
import argparse
from playwright.sync_api import sync_playwright


def open_website(url):

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        print(f"Opening: {url}")

        response = page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=30000
        )

        print(f"Title: {page.title()}")
        print(f"Final URL: {page.url}")

        if response:
            print(f"HTTP status: {response.status}")

        links = page.locator("a[href]").evaluate_all("""
            elements => elements.map(a => ({
                text: a.innerText.trim(),
                url: a.href
            }))
        """)

        print(f"Total links: {len(links)}")

        for link in links:
            if link["text"]:
                print(f'{link["text"]} -> {link["url"]}')

        browser.close()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--url",
        required=True,
        help="Dealership homepage URL"
    )

    args = parser.parse_args()

    open_website(args.url)


if __name__ == "__main__":
    main()


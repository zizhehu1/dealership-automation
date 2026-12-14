
import re
from urllib.parse import urlparse, unquote, parse_qs


def extract_links(page):

    links = page.locator("a[href]").evaluate_all("""
        elements => elements.map(a => ({
            text: a.innerText.trim(),
            url: a.href
        }))
    """)

    return links


def score_inventory_link(link):

    text = link["text"].lower()
    parsed = urlparse(link["url"])
    path = unquote(parsed.path).lower()

    score = 0

    # Positive text features
    text_weights = {
        "new": 30,
        "inventory": 40,
        "vehicles": 20,
        "cars": 20,
        "shop": 10,
        "search": 10
    }

    for word, weight in text_weights.items():
        if re.search(r"\b" + word + r"\b", text):
            score += weight

    # Positive URL features
    path_patterns = [
        "searchnew",
        "new-inventory",
        "newinventory",
        "inventory/new",
        "new-vehicles",
        "new-cars",
        "/new/"
    ]

    if any(pattern in path for pattern in path_patterns):
        score += 60

    # General inventory feature
    if "inventory" in path:
        score += 20

    # Negative features
    negative_words = [
        "used",
        "pre-owned",
        "preowned",
        "service",
        "specials",
        "testdrive",
        "test-drive",
        "trade",
        "finance",
        "parts",
        "contact"
    ]

    for word in negative_words:
        if word in text or word in path:
            score -= 100

    # Analyze vehicle condition in query parameters
    query = parse_qs(parsed.query.lower())

    condition_keys = [
        "tp",
        "type",
        "condition",
        "vehicletype",
        "vehiclecondition"
    ]

    conditions = {
        value.strip("/")
        for key in condition_keys
        for value in query.get(key, [])
    }

    is_search_page = any(
        word in path
        for word in ("search", "inventory", "vehicles")
    )

    if is_search_page:

        if "new" in conditions:
            score += 60

        if conditions.intersection(
            {"used", "preowned", "pre-owned", "certified"}
        ):
            score -= 100

    # Prefer unfiltered inventory pages
    # Penalize additional inventory filters
    extra_filters = set(query) - set(condition_keys)

    score -= 25 * len(extra_filters)

    return score


def find_inventory(page):

    links = extract_links(page)

    home = urlparse(page.url)
    candidates = {}

    for link in links:

        url = link["url"]
        parsed = urlparse(url)

        # Only consider HTTP and HTTPS links
        if parsed.scheme not in ("http", "https"):
            continue

        # Stay on the dealership website
        if parsed.hostname != home.hostname:
            continue

        # Ignore navigation anchors
        if parsed.fragment:
            continue

        # Ignore links to the current page
        if url == page.url:
            continue

        score = score_inventory_link(link)

        if score < 60:
            continue

        # Keep the highest score for duplicate URLs
        if url not in candidates or score > candidates[url]["score"]:

            candidates[url] = {
                "text": link["text"],
                "url": url,
                "score": score
            }

    ranked = sorted(
        candidates.values(),
        key=lambda x: x["score"],
        reverse=True
    )

    print("\nInventory candidates:")

    for candidate in ranked[:5]:

        print(
            f'Score: {candidate["score"]} | '
            f'{candidate["text"]} | '
            f'{candidate["url"]}'
        )

    if not ranked:
        return None

    return ranked[0]["url"]


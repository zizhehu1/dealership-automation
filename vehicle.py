import re
import time
from urllib.parse import urlparse, unquote

from inventory import extract_links


VIN_PATTERN = re.compile(
    r"(?<![A-Z0-9])[A-HJ-NPR-Z0-9]{17}(?![A-Z0-9])"
)


def extract_vin(url):

    match = VIN_PATTERN.search(unquote(url).upper())

    if match:
        return match.group()

    return None


def score_vehicle_link(link):

    text = " ".join(link["text"].lower().split())
    path = unquote(urlparse(link["url"]).path).lower()

    excluded = [
        "payment",
        "finance",
        "credit",
        "trade",
        "test drive",
        "testdrive",
        "specials",
        "service",
        "window sticker"
    ]

    if any(word in text or word in path for word in excluded):
        return -100

    score = 0

    if extract_vin(link["url"]):
        score += 100

    if "view vehicle details" in text:
        score += 60

    elif "view details" in text:
        score += 50

    if "vehicle-details" in path:
        score += 40

    if "/vdp/" in path:
        score += 40

    if "new-" in path or "/new/" in path:
        score += 30

    # Recognize vehicle detail URLs with opaque inventory IDs
    if re.search(
        r"^/new/[^/]+/(?:19|20)[0-9]{2}-[^/]+-[0-9a-f]{32}\.html?/?$",
        path,
        re.I
    ):
        score += 80

    return score


def collect_candidates(page):

    candidates = {}
    hostname = urlparse(page.url).hostname

    for frame in page.frames:

        try:
            links = extract_links(frame)

        except Exception:
            continue

        for link in links:

            parsed = urlparse(link["url"])

            if parsed.scheme not in ("http", "https"):
                continue

            if parsed.hostname != hostname:
                continue

            # Normalize recognized vehicle detail URLs
            if parsed.fragment:

                if (
                    parsed.path.lower().startswith("/viewdetails/new/")
                    and extract_vin(parsed.path)
                    and parsed.fragment.lower() == "transact"
                ):

                    from urllib.parse import parse_qs

                    query = parse_qs(parsed.query)

                    if not set(query).issubset({"type", "term"}):
                        continue

                    parsed = parsed._replace(
                        query="",
                        fragment=""
                    )

                    link = {
                        **link,
                        "url": parsed.geturl()
                    }

                else:
                    continue

            if link["url"] == page.url:
                continue

            score = score_vehicle_link(link)

            if score < 80:
                continue

            vin = extract_vin(link["url"])

            key = vin or link["url"]

            candidate = {
                "text": link["text"],
                "url": link["url"],
                "vin": vin,
                "score": score
            }

            if key not in candidates:
                candidates[key] = candidate

            elif score > candidates[key]["score"]:
                candidates[key] = candidate

    return sorted(
        candidates.values(),
        key=lambda x: x["score"],
        reverse=True
    )


def find_vehicle(page, timeout=20):

    start = time.monotonic()

    while time.monotonic() - start < timeout:

        candidates = collect_candidates(page)

        if candidates:

            print(f"\nFound {len(candidates)} vehicle candidates.")

            for candidate in candidates[:5]:

                print(
                    f'Score: {candidate["score"]} | '
                    f'VIN: {candidate["vin"]} | '
                    f'{candidate["url"]}'
                )

            return candidates[0]["url"]

        page.wait_for_timeout(1000)

    return None

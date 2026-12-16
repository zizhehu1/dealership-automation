# Dealership Automation

A deterministic browser automation tool that discovers
new vehicle inventory, selects a vehicle, and identifies
its inquiry form from a dealership homepage URL.

The project uses Python and Playwright.
No LLM calls are required at runtime.

## Installation

Python 3.9 or later is required.

```bash
git clone https://github.com/zizhehu1/dealership-automation.git
cd dealership-automation

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
python -m playwright install chromium
```

## Usage

Run the program with a dealership homepage URL:

```bash
python main.py --url "https://www.oakbrooktoyota.com/"
```

Headless mode is also available:

```bash
python main.py --url "https://www.oakbrooktoyota.com/" --headless
```

External dealership websites are currently tested in
navigation-only mode. Form submission is restricted
to the local test environment.

## Algorithm

The workflow consists of the following steps:

1. Open the dealership homepage.
2. Extract and rank potential inventory links.
3. Open the new vehicle inventory page.
4. Identify and rank vehicle detail page links.
5. Extract the VIN from the URL or page title.
6. Identify an inquiry button or link.
7. Scan the page and dynamically loaded iframes.
8. Classify contact fields using HTML attributes and labels.
9. Fill and submit the form in the local test environment.
10. Verify the HTTP response and confirmation message.

The implementation uses rule-based scoring, regular
expressions, DOM inspection, and dynamic polling.

## Project Structure

| File | Description |
|---|---|
| main.py | CLI and main execution pipeline |
| inventory.py | Inventory link discovery and scoring |
| vehicle.py | Vehicle discovery and VIN extraction |
| form.py | Form inspection and field classification |
| modal.py | Inquiry controls and dynamic form discovery |
| fill.py | Semantic field mapping and local form filling |
| submission.py | Local submission and response monitoring |
| confirmation.py | Confirmation result classification |
| mock_server.py | Local dealership test environment |
| test_submission.py | Local end-to-end submission test |
| test_confirmation.py | Confirmation unit tests |
| test_fill.py | Field mapping and consent handling test |

## Dealership Test Results

Ten dealerships were tested during development.

| Dealership | Inventory | VDP | Inquiry Form | Result |
|---|---|---|---|---|
| Oakbrook Toyota | Pass | Pass | Pass | Navigation passed |
| McGrath City Honda | Blocked | - | - | HTTP 403 |
| Fair Oaks Ford | - | - | - | HTTP 403 |
| BMW of Elmhurst | Pass | Pass | Pass | Navigation passed |
| Mercedes-Benz of Orland Park | Pass | Pass | Pass | Navigation passed |
| McGrath City Hyundai | Pass | Pass | Fail | Interactive sales assistant |
| McGrath Lexus of Westmont | Fail | - | - | Inventory not found |
| Audi Westmont | Pass | Pass | Unverified | Form purpose unclear |
| Marino Chevrolet | Pass | Pass | Pass | Navigation passed |
| Berwyn Kia | Pass | Pass | Pass | Navigation passed |

### Summary

- Websites tested: 10
- Inventory pages successfully reached: 7/10
- Vehicle detail pages successfully reached: 7/10
- Inquiry forms successfully discovered: 5/10
- Websites returning HTTP 403: 2/10
- Confirmed live submissions: 0/10
- Local end-to-end submission: Passed
- Unit tests: 10/10 passed
- Runtime LLM calls: 0

These results were collected across development versions.
They represent navigation and form discovery performance,
not confirmed live submission performance.

## Engineering Challenges

### 1. Dynamically Generated Third-Party Forms

At Oakbrook Toyota, the initial implementation selected
a hidden native inquiry form.

The inquiry button was clicked successfully, but the
selected form remained hidden. Further DOM inspection
showed that the actual contact form was dynamically
loaded inside a TradePending iframe.

The iframe index also changed between runs.

I replaced the static form selection approach with
dynamic scanning across all frames after the button
click. The new implementation successfully discovered
the contact form in 0.70 seconds during testing.

### 2. Numeric HTML Field IDs

At BMW of Elmhurst, contact fields used numeric IDs
rather than descriptive field names.

The original classifier could not identify these fields.

I added HTML label extraction and input type detection.
This allowed the program to identify contact fields
without relying on dealership-specific IDs.

### 3. Vehicle URLs Without VINs

Mercedes-Benz of Orland Park used 32-character
hexadecimal identifiers in its vehicle URLs instead
of VINs.

I added a URL pattern for these identifiers and extended
VIN extraction to include the vehicle page title.

The revised implementation discovered 23 vehicle
candidates and successfully extracted the selected VIN.

### 4. URL Fragments and Non-Standard Inquiry Controls

McGrath City Hyundai included transaction-related query
parameters and fragments in its vehicle detail links.

The original filtering logic rejected these URLs.

I implemented targeted URL normalization for recognized
vehicle detail paths. This allowed the program to
discover 12 vehicle candidates.

The website also used HTML anchors without href
attributes for inquiry controls. I added a visible-text
locator fallback to support these elements.

The resulting sales assistant workflow remains
unsupported.

### 5. HTTP Access Restrictions

Two dealerships returned HTTP 403.

The program classifies access restrictions as BLOCKED
and stops rather than attempting to bypass them.

## Local Testing

Start the local mock dealership in one terminal:

```bash
python mock_server.py
```

In another terminal, run:

```bash
python main.py --url "http://127.0.0.1:8000/dealer"
```

The local workflow includes inventory discovery,
vehicle selection, dynamic iframe discovery, field
mapping, HTTP POST submission, and receipt confirmation.

A successful local test produces:

```text
Submission HTTP status: 200
FINAL RESULT: CONFIRMED
```

Run the unit tests:

```bash
python -m unittest test_confirmation test_fill -v
```

All ten tests passed during development.

The tests cover successful confirmation, validation
errors, server errors, access restrictions, CAPTCHA
detection, missing responses, false positives, numeric
field IDs, ZIP codes, and consent checkbox handling.

## Result States and Exit Codes

| Result | Exit Code | Description |
|---|---|---|
| CONFIRMED | 0 | Explicit receipt confirmation |
| NAVIGATION_ONLY | 0 | Navigation and form discovery completed |
| FAILED | 1 | Workflow could not be completed |
| INVALID_URL | 2 | Invalid input URL |
| BLOCKED | 3 | Access restricted |
| UNCONFIRMED | 4 | No explicit receipt confirmation |

A NAVIGATION_ONLY result does not indicate that an
inquiry was submitted.

## Current Limitations

- Live submissions have not been tested.
- Submission is currently restricted to the local fixture.
- Interactive sales assistants and multi-step purchase
  workflows are not supported.
- Some websites restrict automated access.
- Rule-based form discovery cannot guarantee that every
  contact form is a vehicle inquiry form.
- Headless compatibility across live dealerships has
  not been fully evaluated.
- Additional regression testing across dealerships
  is needed.

The target of five confirmed live submissions has not
yet been demonstrated.

## Author

Zizhe (James) Hu

## Final Regression Testing

All 18 unit and integration tests passed.

Additional tests cover:
- Dynamic iframe replacement
- Blocked button interaction
- Required field validation
- CAPTCHA error classification
- Confirmation detection

The final local end-to-end test completed in
4.38 seconds with HTTP 200, CONFIRMED,
and exit code 0.

## Live Submission Results

| Dealership | Result |
|---|---|
| Oakbrook Toyota | UNCONFIRMED - HTTP 200 |
| Berwyn Kia | UNCONFIRMED - click exception |
| Marino Chevrolet | CAPTCHA validation failed |
| BMW of Elmhurst | BLOCKED - HTTP 403 |
| Mercedes-Benz | Not submitted - consent review |

Three live submission attempts were performed.
No live receipt has been independently confirmed.

Duplicate submission prevention is implemented.
CAPTCHA and access restrictions are respected.

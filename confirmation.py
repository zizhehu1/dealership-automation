import re


SUCCESS_PATTERNS = [
    r"thank you for your inquiry",
    r"thank you for contacting us",
    r"your (inquiry|request|message) has been received",
    r"your (inquiry|request|message) was successfully submitted",
    r"your submission was successful"
]

ERROR_PATTERNS = [
    r"invalid email",
    r"invalid phone",
    r"missing required fields",
    r"submission failed",
    r"unable to submit",
    r"please enter a valid"
]

BLOCKED_PATTERNS = [
    r"please complete the captcha",
    r"verify that you are human",
    r"access denied",
    r"too many requests"
]


def classify_confirmation(status, before, after):

    before = " ".join(before.lower().split())
    after = " ".join(after.lower().split())

    if status in (401, 403, 429):
        return "BLOCKED"

    if status is None:
        return "UNCONFIRMED"

    if status >= 400:
        return "FAILED"

    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, after):
            return "BLOCKED"

    for pattern in ERROR_PATTERNS:
        if re.search(pattern, after):
            return "FAILED"

    for pattern in SUCCESS_PATTERNS:

        new_match = re.search(pattern, after)
        old_match = re.search(pattern, before)

        if new_match and not old_match:
            return "CONFIRMED"

    return "UNCONFIRMED"

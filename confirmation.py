import re


SUCCESS_PATTERNS = [
    r"thank you for your inquiry",
    r"thank you for contacting us",
    r"your (inquiry|request|message) has been received",
    r"your (inquiry|request|message) was successfully submitted",
    r"your submission was successful",
    r"your (inquiry|request|message) has been successfully submitted",
    r"we have received your (inquiry|request|message)"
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
    r"please complete (?:the )?(?:re)?captcha",
    r"verify that you are human",
    r"access denied",
    r"too many requests",
    r"error with (?:the )?recaptcha",
    r"(?:re)?captcha (?:validation|verification) failed"
]


def normalize(text):
    return " ".join(text.lower().split())


def new_match(patterns, before, after):
    return any(
        re.search(pattern, after)
        and not re.search(pattern, before)
        for pattern in patterns
    )


def classify_confirmation(status, before, after):

    before = normalize(before)
    after = normalize(after)

    if status in (401, 403, 429):
        return "BLOCKED"

    if new_match(BLOCKED_PATTERNS, before, after):
        return "BLOCKED"

    if status is not None and status >= 400:
        return "FAILED"

    if new_match(ERROR_PATTERNS, before, after):
        return "FAILED"

    if status is None or not 200 <= status < 300:
        return "UNCONFIRMED"

    if new_match(SUCCESS_PATTERNS, before, after):
        return "CONFIRMED"

    return "UNCONFIRMED"

from validation import validate_form
import os
import re
import time

from pathlib import Path
from urllib.parse import urlparse, unquote_plus

from form import classify_field
from confirmation import classify_confirmation


SITES = {
    "www.oakbrooktoyota.com": {
        "frames": {"plugin.tradepending.com",
                   "www.oakbrooktoyota.com"},
        "trigger": "Request Pricing Details"
    },
    "www.elmhurstbmw.com": {
        "frames": {"www.elmhurstbmw.com"},
        "trigger": "Get the McGrath Price"
    },
    "www.mercedesbenzorlandpark.com": {
        "frames": {"www.mercedesbenzorlandpark.com"},
        "trigger": "Request More Info"
    },
    "www.marinochevrolet.com": {
        "frames": {"www.marinochevrolet.com"},
        "trigger": "Confirm Availability"
    },
    "www.berwynkia.com": {
        "frames": {"www.berwynkia.com"},
        "trigger": "Confirm Availability"
    }
}


def live_allowed(url):

    parsed = urlparse(url)

    return (
        parsed.scheme == "https"
        and parsed.hostname in SITES
        and parsed.username is None
        and parsed.password is None
        and parsed.port in (None, 443)
    )


def snapshot(page, frame, allowed_hosts):

    texts = []
    original = urlparse(frame.url)

    for current in page.frames:
        try:
            if current.is_detached():
                continue

            target = urlparse(current.url)

            if (
                target.scheme != "https"
                or target.hostname not in allowed_hosts
            ):
                continue

            # Include the original form frame or its replacement.
            if (
                current != page.main_frame
                and current != frame
                and (
                    target.hostname != original.hostname
                    or target.path != original.path
                )
            ):
                continue

            text = current.locator("body").inner_text(
                timeout=1500
            )

            if text not in texts:
                texts.append(text)

        except Exception as error:
            print("Snapshot error:", type(error).__name__)

    return "\n".join(texts)


def submit_live(page, form, homepage, audit):

    if not live_allowed(homepage):
        return "BLOCKED"

    host = urlparse(homepage).hostname
    config = SITES[host]

    if urlparse(page.url).hostname != host:
        return "BLOCKED"

    if urlparse(page.url).scheme != "https":
        return "BLOCKED"

    if audit.get("trigger") != config["trigger"]:
        print("Inquiry purpose not verified.")
        return "BLOCKED"

    handle = form.element_handle(timeout=5000)

    if handle is None:
        return "FAILED"

    frame = handle.owner_frame()

    if frame is None:
        return "FAILED"

    frame_url = urlparse(frame.url)

    if (
        frame_url.scheme != "https"
        or frame_url.hostname not in config["frames"]
    ):
        return "BLOCKED"

    email = os.environ.get("DEALER_TEST_EMAIL", "").strip()

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        print("Set an authorized DEALER_TEST_EMAIL first.")
        return "FAILED"

    data = {
        "first_name": "Test",
        "last_name": "Lead",
        "email": email,
        "phone": os.environ["DEALER_TEST_PHONE"],
        "comments": (
            "Authorized automation test. Please disregard."
        ),
        "zip": os.environ.get("DEALER_TEST_ZIP", "")
    }

    fields = form.locator(
        "input:visible, textarea:visible"
    )

    mapped = {}

    for i in range(fields.count()):

        field = fields.nth(i)

        info = field.evaluate("""
            e => ({
                name: e.name || "",
                id: e.id || "",
                type: e.type || "",
                placeholder: e.placeholder || "",
                label: Array.from(e.labels || [])
                    .map(l => l.textContent.trim()).join(" ")
            })
        """)

        if info["type"] not in (
            "text", "email", "tel", "textarea", "number"
        ):
            continue

        category = classify_field(info)

        if category not in data:
            continue

        if not field.is_editable():
            continue

        if category in mapped:
            print("Ambiguous field:", category)
            return "FAILED"

        mapped[category] = field

    required = {
        "first_name", "last_name", "email", "phone"
    }

    if not required.issubset(mapped):
        print("Missing contact fields.")
        return "FAILED"

    consent = form.locator(
        'input[type="checkbox"]:visible'
    )

    for i in range(consent.count()):

        checkbox = consent.nth(i)

        if (
            checkbox.get_attribute("required") is not None
            or checkbox.get_attribute("aria-required") == "true"
        ):
            print("Required consent detected.")
            return "BLOCKED"

        if checkbox.is_checked():

            if (
                host == "www.oakbrooktoyota.com"
                and checkbox.get_attribute("id") == "optin-checkbox"
                and checkbox.get_attribute("name") == "optin"
            ):
                if os.environ.get(
                    "DEALER_TEST_CARRIER_AUTHORIZED"
                ) != "yes":
                    print("Carrier disclosure authorization required.")
                    return "BLOCKED"

                checkbox.uncheck(timeout=5000)

                if checkbox.is_checked():
                    print("Unable to opt out.")
                    return "BLOCKED"

                print("Optional marketing consent disabled.")

            else:
                print("Unknown consent requires review.")
                return "BLOCKED"

    submit = form.get_by_role(
        "button",
        name=re.compile(
            r"^(submit|submit inquiry|submit request|"
            r"send message|send request|get quote|"
            r"confirm availability|check availability|"
            r"request information|request more info)$",
            re.I
        )
    )

    # Support a visible external submit button.
    if (
        host == "www.marinochevrolet.com"
        and submit.count() <= 1
        and (
            submit.count() == 0
            or not submit.is_visible()
        )
    ):
        associated = form.evaluate("""
            f => {
                const modal = f.closest(
                    "#modal__gform_10"
                );

                if (!modal || f.id !== "gform_10")
                    return false;

                const buttons = modal.querySelectorAll(
                    "button#custom-submit-btn"
                );

                return (
                    modal.querySelectorAll("form").length === 1
                    && buttons.length === 1
                    && buttons[0].type === "submit"
                    && !buttons[0].disabled
                    && buttons[0].innerText.trim()
                        === "Check Availability"
                );
            }
        """)

        if associated:
            external = frame.locator(
                "#modal__gform_10 button#custom-submit-btn"
            )

            if (
                external.count() == 1
                and external.is_visible()
                and external.is_enabled()
            ):
                submit = external
                print("External submit control verified.")

    if submit.count() != 1 or not submit.is_visible():
        print("Submit control not verified.")
        print("Matching submit controls:", submit.count())

        controls = form.locator(
            'button, input[type="submit"], '
            'input[type="button"], [role="button"]'
        ).evaluate_all("""
            elements => elements.map(e => ({
                tag: e.tagName,
                id: e.id,
                type: e.type,
                text: e.innerText || "",
                value: e.value || "",
                disabled: e.disabled,
                visible: e.getClientRects().length > 0
            }))
        """)

        for control in controls:
            print("SUBMIT CONTROL:", control)

        return "FAILED"

    # Prevent duplicate live test attempts.
    attempts = Path("live_attempts")
    attempts.mkdir(exist_ok=True)

    marker = attempts / (host + ".attempt")

    try:
        with marker.open("x") as f:
            f.write("Live test attempt initiated.\n")
    except FileExistsError:
        print("Previous live attempt exists. Stopping.")
        return "BLOCKED"

    for category, field in mapped.items():

        if data[category]:
            field.fill(data[category])
            print("Filled:", category)

    invalid_fields = validate_form(form)

    if invalid_fields:
        for field in invalid_fields:
            print("INVALID FIELD:", field)

        marker.write_text("FAILED_VALIDATION" + chr(10))
        return "FAILED"

    print("Native form validation passed.")

    def diagnostic_lines():
        lines = set()

        for current in page.frames:
            try:
                domain = urlparse(current.url).hostname

                if domain not in config["frames"]:
                    continue

                body = current.locator("body").inner_text(
                    timeout=1500
                )

                for line in body.splitlines():
                    line = line.strip()

                    if re.search(
                        r"thank|success|received|submitted|"
                        r"confirm|error|invalid|verify|"
                        r"verification|failed|required|"
                        r"contact|request",
                        line,
                        re.I
                    ):
                        line = line.replace(email, "[EMAIL]")
                        line = re.sub(
                            r"\\b\\d{3}[-. ]?\\d{3}[-. ]?\\d{4}\\b",
                            "[PHONE]",
                            line
                        )
                        lines.add(line[:300])

            except Exception:
                continue

        return lines

    before = snapshot(page, frame, config["frames"])
    before_lines = diagnostic_lines()

    responses = []

    def observe_response(response):

        try:
            request = response.request
            target = urlparse(response.url)

            if request.method != "POST":
                return

            if target.scheme != "https":
                return

            if target.hostname not in config["frames"]:
                return

            if request.frame not in (
                frame, page.main_frame
            ):
                return

            body = unquote_plus(
                request.post_data or ""
            ).lower()

            if email.lower() not in body:
                return

            responses.append(response.status)

            print("Response host:", target.hostname)
            print("Matching POST status:", response.status)

        except Exception:
            pass

    page.on("response", observe_response)

    print("Submitting authorized test inquiry once.")

    try:
        submit.click(trial=True, timeout=5000)
        print("Submit button is actionable.")
        submit.click(timeout=5000)
    except Exception as error:
        print("SUBMISSION ERROR TYPE:", type(error).__name__)

        message = str(error)
        for key in ("DEALER_TEST_EMAIL", "DEALER_TEST_PHONE"):
            value = os.environ.get(key)
            if value:
                message = message.replace(value, "[REDACTED]")

        print("SUBMISSION ERROR:", message)
        print("Observed POST responses:", responses)
        print("Submission state uncertain.")
        marker.write_text("UNCONFIRMED" + chr(10))
        return "UNCONFIRMED"

    start = time.monotonic()

    while time.monotonic() - start < 20:

        page.wait_for_timeout(500)

        after = snapshot(page, frame, config["frames"])

        if not responses:
            result = classify_confirmation(None, before, after)

            if result in ("BLOCKED", "FAILED"):
                marker.write_text(result + chr(10))
                return result

        if responses:

            status = responses[-1]

            result = classify_confirmation(
                status, before, after
            )

            if result != "UNCONFIRMED":
                marker.write_text(result + "\n")
                return result

    print("POST-SUBMISSION DIAGNOSTICS")

    new_lines = diagnostic_lines() - before_lines

    if any(
        re.search(
            r"error with (?:the )?recaptcha|"
            r"captcha verification failed|"
            r"please complete (?:the )?captcha",
            line,
            re.I
        )
        for line in new_lines
    ):
        print("BLOCKED: CAPTCHA validation failed.")
        marker.write_text("BLOCKED" + chr(10))
        return "BLOCKED"


    for line in sorted(new_lines)[:30]:
        print("NEW TEXT:", line)

    if not new_lines:
        print("No new relevant text detected.")

    marker.write_text("UNCONFIRMED\n")

    return "UNCONFIRMED"

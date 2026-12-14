import re
import time
from urllib.parse import urlparse

from playwright.sync_api import TimeoutError
from form import classify_field


def find_visible_forms(page):

    candidates = []

    required = {
        "first_name",
        "last_name",
        "email",
        "phone"
    }

    for frame in page.frames:

        try:

            forms = frame.locator("form:visible")

            for i in range(forms.count()):

                form = forms.nth(i)

                fields = form.locator(
                    "input:visible, textarea:visible, select:visible"
                ).evaluate_all("""
                    elements => elements.map(e => ({
                        name: e.name || "",
                        id: e.id || "",
                        type: e.type || "",
                        placeholder: e.placeholder || "",
                label: Array.from(e.labels || [])
                    .map(l => l.textContent.trim()).join(" ")
                    }))
                """)

                mapped = {}

                for field in fields:

                    if field["type"] in (
                        "hidden", "checkbox", "radio",
                        "submit", "button"
                    ):
                        continue

                    category = classify_field(field)

                    if category:
                        mapped[category] = field

                if not required.issubset(mapped):
                    continue

                candidates.append({
                    "frame": frame,
                    "form": form,
                    "fields": mapped
                })

        except Exception as error:

            print(f"Frame inspection failed: {error}")

    return candidates


def wait_for_visible_form(page, timeout=15):

    start = time.monotonic()

    while time.monotonic() - start < timeout:

        candidates = find_visible_forms(page)

        if len(candidates) == 1:

            candidate = candidates[0]
            frame = candidate["frame"]

            elapsed = time.monotonic() - start

            print(f"Form discovered after {elapsed:.2f}s")
            print(f"Frame host: {urlparse(frame.url).hostname}")

            print("Detected fields:")

            for name, field in candidate["fields"].items():
                print(f"  {name}: {field['id']}")

            return candidate["form"]

        if len(candidates) > 1:

            print("AMBIGUOUS: Multiple visible forms found.")
            return None

        page.wait_for_timeout(500)

    return None


def open_inquiry_form(page, candidates, audit=None):

    patterns = [
        r"^confirm availability",
        r"^check availability",
        r"^request pricing",
        r"^get (?:the )?out[- ]the[- ]door price$",
        r"^get (?:the )?[\w -]+ price$",
        r"^get (?:your )?e[- ]?price$",
        r"^request (?:more )?info(?:rmation)?",
        r"^get more information",
        r"^get today's price"
    ]

    existing = find_visible_forms(page)

    if existing:

        print("Visible form already exists.")
        for candidate in existing:

            form = candidate["form"]
            frame = candidate["frame"]

            print("Existing form host:",
                  urlparse(frame.url).hostname)

            print("FORM TEXT:",
                  form.inner_text()[:600])

            print("FORM CONTEXT:", form.evaluate("""
                e => {
                    const container = e.closest(
                        '[role="dialog"], section, article'
                    ) || e.parentElement;

                    return Array.from(
                        container.querySelectorAll(
                            'h1, h2, h3, h4'
                        )
                    ).map(x => x.innerText).join(" | ")
                }
            """)[:300])

            print("FORM BUTTONS:", form.locator(
                "button:visible, input[type='submit']:visible"
            ).evaluate_all("""
                elements => elements.map(
                    e => e.innerText || e.value || ""
                )
            """))

        print("Inspect its purpose before continuing.")
        return None

    link_patterns = {
        r"^confirm availability",
        r"^check availability",
        r"^get (?:your )?e[- ]?price$",
        r"^get (?:the )?out[- ]the[- ]door price$"
    }

    for pattern in patterns:

        buttons = page.get_by_role(
            "button",
            name=re.compile(pattern, re.I)
        )

        if (
            buttons.count() == 0
            and pattern in link_patterns
        ):
            buttons = page.get_by_role(
                "link",
                name=re.compile(pattern, re.I)
            )

        # Fallback for JavaScript-driven inquiry anchors
        if (
            buttons.count() == 0
            and pattern in link_patterns
        ):
            buttons = page.locator(
                "a:not([href]):visible"
            ).filter(
                has_text=re.compile(pattern, re.I)
            )

            print(f"HTML anchor matches: {buttons.count()}")

        for i in range(buttons.count()):

            button = buttons.nth(i)

            if not button.is_visible():
                continue

            if button.evaluate("e => !!e.closest('form')"):
                continue

            text = " ".join(button.inner_text().split())

            print(f"\nOpening inquiry: {text}")

            try:

                button.click(timeout=5000)

                print("Button clicked successfully.")

            except TimeoutError as error:

                print(f"FAILED: Click timeout: {error}")
                return None

            print("Scanning all frames for visible forms...")

            form = wait_for_visible_form(page)

            if form is not None:

                if audit is not None:
                    audit["trigger"] = text

                checkboxes = form.locator(
                    'input[type="checkbox"]:visible'
                ).evaluate_all("""
                    elements => elements.map(e => ({
                        name: e.name,
                        id: e.id,
                        required: e.required,
                        aria_required: e.getAttribute("aria-required"),
                        checked: e.checked,
                        surrounding_text: e.parentElement
                            ?.parentElement?.innerText || "", 
                        label: Array.from(e.labels || [])
                            .map(l => l.textContent.trim()).join(" ")
                    }))
                """)

                for checkbox in checkboxes:
                    print("CONSENT:", checkbox)

                print("FORM CONTEXT START")
                print(form.evaluate(
                    "e => e.ownerDocument.body.innerText"
                ))
                print("FORM CONTEXT END")

                print("Visible contact form discovered.")
                return form

            print("POST-CLICK DIAGNOSTICS")
            print("Browser pages:", len(page.context.pages))

            for current in page.context.pages:

                for frame in current.frames:

                    try:

                        fields = frame.locator(
                            "input:visible, textarea:visible, select:visible"
                        ).evaluate_all("""
                            elements => elements.map(e => ({
                                name: e.name || "",
                                id: e.id || "",
                                type: e.type || "",
                                placeholder: e.placeholder || "",
                                label: Array.from(e.labels || [])
                                    .map(l => l.textContent.trim()).join(" "),
                                inside_form: !!e.closest("form")
                            }))
                        """)

                        if fields:

                            print("Frame host:", urlparse(frame.url).hostname)
                            print("Visible fields:", len(fields))

                            for field in fields[:20]:
                                print("VISIBLE FIELD:", field)

                    except Exception as error:
                        print("Inspection error:", error)

            print("FAILED: Suitable visible form not found.")
            return None

    print("\\nAvailable visible buttons and controls:")

    for frame in page.frames:

        try:

            controls = frame.locator(
                "button:visible, "
                "a:visible, "
                "[role='button']:visible, "
                "input[type='button']:visible"
            ).evaluate_all("""
                elements => elements.map(e => ({
                    tag: e.tagName,
                    text: (
                        e.innerText ||
                        e.value ||
                        e.getAttribute("aria-label") ||
                        ""
                    ).trim(),
                    id: e.id || ""
                }))
            """)

            for item in controls:

                if item["text"]:

                    print(
                        item["tag"],
                        "|", item["text"],
                        "| ID:", item["id"]
                    )

        except Exception as error:

            print(f"Inspection error: {error}")

    print("FAILED: Inquiry button not found.")

    return None

import re


def normalize(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def classify_field(field):

    text = normalize(" ".join(
        field.get(key, "")
        for key in ("name", "id", "placeholder", "label")
    ))

    kind = field.get("type", "")

    if kind in ("hidden", "checkbox", "radio",
                "submit", "button", "select-one"):
        return None

    if "firstname" in text or "fname" in text:
        return "first_name"

    if "lastname" in text or "lname" in text:
        return "last_name"

    if "email" in text or kind == "email":
        return "email"

    if "phone" in text or "mobile" in text or kind == "tel":
        return "phone"

    if (
        "zipcode" in text
        or "postalcode" in text
        or any(
            normalize(field.get(key, "")) == "zip"
            for key in ("name", "id", "label", "placeholder")
        )
    ):
        return "zip"

    if "comment" in text or "message" in text:
        return "comments"

    return None


def inspect_forms(page):

    candidates = []

    for frame_index, frame in enumerate(page.frames):

        try:
            forms = frame.locator("form")

            for i in range(forms.count()):

                form = forms.nth(i)

                data = form.evaluate("""
                    form => ({
                        id: form.id || "",
                        text: form.textContent.trim(),

                        fields: Array.from(
                            form.querySelectorAll(
                                "input, textarea, select"
                            )
                        ).map(e => ({
                            name: e.name || "",
                            id: e.id || "",
                            type: e.type || "",
                            placeholder: e.placeholder || "",
                label: Array.from(e.labels || [])
                    .map(l => l.textContent.trim()).join(" ")
                        }))
                    })
                """)

                print("\\nInspecting form:", data["id"])

                for field in data["fields"]:
                    if field["type"] != "hidden":
                        print("RAW FIELD:", field)

                labels = form.locator("label").evaluate_all("""
                    elements => elements.map(e => ({
                        text: e.textContent.trim(),
                        target: e.htmlFor
                    }))
                """)

                for label in labels:
                    print("RAW LABEL:", label)

                mapped = {}

                for field in data["fields"]:

                    if field["type"] in (
                        "hidden", "checkbox", "radio",
                        "submit", "button"
                    ):
                        continue

                    category = classify_field(field)

                    if category:
                        mapped[category] = field

                score = 0

                for category in (
                    "first_name", "last_name",
                    "email", "phone"
                ):
                    if category in mapped:
                        score += 25

                text = data["text"].lower()

                if any(word in text for word in (
                    "get quote", "pricing",
                    "availability", "inquiry"
                )):
                    score += 40

                if any(word in text for word in (
                    "send to friend", "test drive",
                    "credit application"
                )):
                    score -= 100

                candidates.append({
                    "frame": frame_index,
                    "form": i,
                    "id": data["id"],
                    "visible": form.is_visible(),
                    "score": score,
                    "fields": mapped
                })

        except Exception as error:
            print(f"Frame inspection failed: {error}")

    candidates.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    print("\nForm candidates:")

    for item in candidates:

        print(
            f"Frame: {item['frame']} | "
            f"Form: {item['form']} | "
            f"ID: {item['id']} | "
            f"Score: {item['score']} | "
            f"Visible: {item['visible']}"
        )

        for category, field in item["fields"].items():
            print(f"  {category}: {field['id']}")

    return candidates

import re


def normalize(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def classify_field(field):

    text = normalize(
        field["name"] + " " +
        field["id"] + " " +
        field["placeholder"]
    )

    if "firstname" in text or "fname" in text:
        return "first_name"

    if "lastname" in text or "lname" in text:
        return "last_name"

    if "email" in text:
        return "email"

    if "phone" in text or "mobile" in text:
        return "phone"

    if "zipcode" in text or "postalcode" in text:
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
                            placeholder: e.placeholder || ""
                        }))
                    })
                """)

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

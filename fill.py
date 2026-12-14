from form import classify_field


TEST_DATA = {
    "first_name": "Test",
    "last_name": "Lead",
    "email": "test@example.com",
    "phone": "202-555-0100",
    "zip": "12345"
}


def fill_test_form(form):

    origin = form.evaluate("e => location.origin")

    if origin != "http://127.0.0.1:8000":
        raise RuntimeError(
            "Submission testing is restricted to the local mock server."
        )

    fields = form.locator(
        "input:visible, textarea:visible"
    )

    mapped = {}

    for i in range(fields.count()):

        field = fields.nth(i)

        data = field.evaluate("""
            e => ({
                name: e.name || "",
                id: e.id || "",
                type: e.type || "",
                placeholder: e.placeholder || "",
                label: Array.from(e.labels || [])
                    .map(l => l.textContent.trim()).join(" ")
            })
        """)

        if data["type"] not in (
            "text", "email", "tel", "number", "textarea"
        ):
            continue

        category = classify_field(data)

        if category not in TEST_DATA:
            continue

        if category in mapped:
            raise RuntimeError(
                f"Ambiguous field: {category}"
            )

        mapped[category] = field

    required = {
        "first_name",
        "last_name",
        "email",
        "phone"
    }

    missing = required - mapped.keys()

    if missing:
        raise RuntimeError(
            f"Missing fields: {missing}"
        )

    for category, field in mapped.items():

        field.fill(TEST_DATA[category])

        print(f"Filled: {category}")

    return True

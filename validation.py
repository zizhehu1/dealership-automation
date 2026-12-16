def validate_form(form):

    return form.evaluate("""
        f => Array.from(f.elements)
            .filter(e => e.willValidate && !e.validity.valid)
            .map(e => ({
                name: e.name || e.id || "unknown",
                type: e.type || "",
                missing: e.validity.valueMissing,
                invalid_format: (
                    e.validity.typeMismatch ||
                    e.validity.patternMismatch
                )
            }))
    """)

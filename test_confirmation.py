import unittest

from confirmation import classify_confirmation


class TestConfirmation(unittest.TestCase):

    def test_success(self):

        self.assertEqual(
            classify_confirmation(
                200,
                "",
                "Your inquiry has been received."
            ),
            "CONFIRMED"
        )

    def test_alternative_success(self):

        self.assertEqual(
            classify_confirmation(
                200,
                "",
                "Thank you for contacting us."
            ),
            "CONFIRMED"
        )

    def test_validation_error(self):

        self.assertEqual(
            classify_confirmation(
                200,
                "",
                "Invalid email address."
            ),
            "FAILED"
        )

    def test_server_error(self):

        self.assertEqual(
            classify_confirmation(500, "", ""),
            "FAILED"
        )

    def test_access_denied(self):

        self.assertEqual(
            classify_confirmation(403, "", ""),
            "BLOCKED"
        )

    def test_captcha(self):

        self.assertEqual(
            classify_confirmation(
                200,
                "",
                "Please complete the CAPTCHA."
            ),
            "BLOCKED"
        )

    def test_no_confirmation(self):

        self.assertEqual(
            classify_confirmation(
                200,
                "",
                "Vehicle details"
            ),
            "UNCONFIRMED"
        )

    def test_false_positive(self):

        self.assertEqual(
            classify_confirmation(
                200,
                "Thank you for contacting us.",
                "Thank you for contacting us."
            ),
            "UNCONFIRMED"
        )

    def test_missing_response(self):

        self.assertEqual(
            classify_confirmation(None, "", ""),
            "UNCONFIRMED"
        )


if __name__ == "__main__":
    unittest.main()

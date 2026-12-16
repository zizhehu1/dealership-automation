import unittest
from confirmation import classify_confirmation


class TestLiveConfirmation(unittest.TestCase):

    def test_toyota_http_200_only(self):
        self.assertEqual(
            classify_confirmation(200, "", ""),
            "UNCONFIRMED"
        )

    def test_chevrolet_captcha(self):
        self.assertEqual(
            classify_confirmation(
                None,
                "This site is protected by reCAPTCHA",
                "There is an error with the reCAPTCHA."
            ),
            "BLOCKED"
        )

    def test_captcha_notice_only(self):
        self.assertEqual(
            classify_confirmation(
                200, "",
                "This site is protected by reCAPTCHA"
            ),
            "UNCONFIRMED"
        )

    def test_redirect_only(self):
        self.assertEqual(
            classify_confirmation(302, "", ""),
            "UNCONFIRMED"
        )

    def test_new_confirmation(self):
        self.assertEqual(
            classify_confirmation(
                200, "",
                "We have received your request."
            ),
            "CONFIRMED"
        )


if __name__ == "__main__":
    unittest.main()

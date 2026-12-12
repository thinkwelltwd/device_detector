from unittest import TestCase

from device_detector import DeviceDetector


BOT_UA = 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'
HUMAN_UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
            '(KHTML, like Gecko) Chrome/80.0.3987.162 Safari/537.36')


class TestBotClassification(TestCase):
    def test_recognized_bots_are_neither_mobile_nor_desktop(self):
        for headers in (
            {}, {'HTTP_SEC_CH_UA_MOBILE': '?1'}, {'HTTP_SEC_CH_UA_MOBILE': '?0'},
            {'Sec-CH-UA-Form-Factors': '"Mobile"'},
            {'Sec-CH-UA-Form-Factors': '"Desktop"'},
        ):
            with self.subTest(headers=headers):
                detector = DeviceDetector(BOT_UA, headers=headers).parse()
                self.assertTrue(detector.is_bot())
                self.assertFalse(detector.is_mobile())
                self.assertFalse(detector.is_desktop())

    def test_non_bot_client_hints_still_classify_mobile_and_desktop(self):
        for hint, mobile, desktop in (('?1', True, False), ('?0', False, True)):
            with self.subTest(hint=hint):
                detector = DeviceDetector(HUMAN_UA, headers={
                    'Sec-CH-UA-Mobile': hint
                }).parse()
                self.assertFalse(detector.is_bot())
                self.assertEqual(detector.is_mobile(), mobile)
                self.assertEqual(detector.is_desktop(), desktop)

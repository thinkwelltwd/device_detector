from unittest import TestCase

from device_detector import DeviceDetector, SoftwareDetector, lookup_user_agent


UA = ('Mozilla/5.0 (Linux; Android 6.0; 4Good Light A103 Build/MRA58K) '
      'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.83 Mobile Safari/537.36')
BOT_UA = 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'


class TestSoftwareDetector(TestCase):
    def setUp(self):
        lookup_user_agent.cache_clear()
        self.addCleanup(lookup_user_agent.cache_clear)

    def test_default_skips_bot_and_device_detection(self):
        detector = SoftwareDetector(UA).parse()
        self.assertIsInstance(detector, SoftwareDetector)
        self.assertTrue(detector.skip_bot_detection)
        self.assertTrue(detector.skip_device_detection)
        self.assertEqual(detector.client_name(), 'Chrome Mobile')
        self.assertEqual(detector.os_name(), 'Android')
        self.assertEqual(detector.device_brand(), '')
        self.assertEqual(detector.device_model(), '')
        self.assertNotIn('device', detector.all_details)
        self.assertFalse(SoftwareDetector(BOT_UA).parse().is_bot())

    def test_explicit_skip_flags_are_accepted_by_both_classes(self):
        for cls in (DeviceDetector, SoftwareDetector):
            with self.subTest(cls=cls):
                detector = cls(UA, True, True).parse()
                self.assertIs(type(detector), cls)
                self.assertEqual(detector.client_name(), 'Chrome Mobile')
                self.assertNotIn('device', detector.all_details)

    def test_cache_bypass_is_supported(self):
        detector = SoftwareDetector(UA, check_cache=False).parse()
        self.assertEqual(detector.os_name(), 'Android')
        self.assertEqual(lookup_user_agent.cache_info().currsize, 0)

    def test_explicit_detection_overrides_are_honored(self):
        detector = SoftwareDetector(BOT_UA, skip_bot_detection=False).parse()
        self.assertTrue(detector.is_bot())

    def test_cache_preserves_detector_class(self):
        normal = DeviceDetector(UA, True, True).parse()
        software = SoftwareDetector(UA).parse()
        self.assertIs(type(normal), DeviceDetector)
        self.assertIs(type(software), SoftwareDetector)
        self.assertEqual(software.all_details, normal.all_details)

    def test_subclasses_are_preserved(self):
        class CustomDetector(SoftwareDetector):
            pass

        self.assertIsInstance(CustomDetector(UA).parse(), CustomDetector)

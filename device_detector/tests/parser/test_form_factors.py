from unittest import TestCase

from device_detector import DeviceDetector
from device_detector.enums import DeviceType
from device_detector.parser.client_hints import ClientHints


class TestFormFactors(TestCase):
    def test_individual_mobile_form_factors_are_sufficient(self):
        for form_factor, expected_type in (
            ('Mobile', DeviceType.Smartphone), ('Tablet', DeviceType.Tablet),
            ('EInk', DeviceType.Tablet), ('Watch', DeviceType.Smartphone),
        ):
            with self.subTest(form_factor=form_factor):
                hints = ClientHints.new({'Sec-CH-UA-Form-Factors': f'"{form_factor}"'})
                self.assertTrue(hints.is_mobile())
                self.assertFalse(hints.is_desktop())
                self.assertEqual(hints.device_type(), expected_type)

    def test_desktop_form_factor_is_read_from_form_factors(self):
        hints = ClientHints.new({'Sec-CH-UA-Form-Factors': '"Desktop"'})
        self.assertTrue(hints.is_desktop())
        self.assertFalse(hints.is_mobile())
        self.assertEqual(hints.device_type(), DeviceType.Desktop)

    def test_explicit_form_factor_takes_precedence_over_mobile_preference(self):
        for form_factor, mobile, expected_mobile, expected_type in (
            ('Tablet', '?0', True, DeviceType.Tablet),
            ('Desktop', '?1', False, DeviceType.Desktop),
        ):
            with self.subTest(form_factor=form_factor, mobile=mobile):
                hints = ClientHints.new({
                    'Sec-CH-UA-Form-Factors': f'"{form_factor}"', 'Sec-CH-UA-Mobile': mobile,
                })
                self.assertEqual(hints.is_mobile(), expected_mobile)
                self.assertEqual(hints.is_desktop(), not expected_mobile)
                self.assertEqual(hints.device_type(), expected_type)

    def test_mobile_hint_fallback_and_unknown_form_factors(self):
        self.assertTrue(ClientHints.new({'Sec-CH-UA-Mobile': '?1'}).is_mobile())
        self.assertTrue(ClientHints.new({'Sec-CH-UA-Mobile': '?0'}).is_desktop())
        self.assertIsNone(ClientHints.new({'Sec-CH-UA-Form-Factors': '"Unknown"'}).device_type())
        hints = ClientHints.new({'Sec-CH-UA': '"Desktop";v="1"'})
        self.assertFalse(hints.is_desktop())

    def test_detector_predicates_use_form_factors_without_mobile_hint(self):
        detector = DeviceDetector('', headers={
            'Sec-CH-UA-Form-Factors': '"Desktop"'
        }, check_cache=False).parse()
        self.assertTrue(detector.is_desktop())
        self.assertFalse(detector.is_mobile())

    def test_multiple_mobile_form_factors_preserve_tablet_classification(self):
        hints = ClientHints.new({'Sec-CH-UA-Form-Factors': '"Mobile", "Tablet"'})
        self.assertTrue(hints.is_mobile())
        self.assertEqual(hints.device_type(), DeviceType.Tablet)

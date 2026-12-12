from unittest import TestCase

from device_detector import DeviceDetector


WINDOWS_UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
              '(KHTML, like Gecko) Chrome/80.0.3987.162 Safari/537.36')
ANDROID_UA = ('Mozilla/5.0 (Linux; arm_64; Android 8.1.0; ZC554KL) '
              'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.174 Mobile Safari/537.36')


class TestOSClientHints(TestCase):
    def test_partial_hints_preserve_user_agent_architecture(self):
        for ua, headers, expected in (
            (WINDOWS_UA, {'Sec-CH-UA-Platform': 'Windows'}, 'x64'),
            (ANDROID_UA, {'Sec-CH-UA-Platform': 'Android'}, 'ARM'),
            (WINDOWS_UA, {'X-Unrelated-Header': 'present'}, 'x64'),
        ):
            with self.subTest(headers=headers, expected=expected):
                detector = DeviceDetector(ua, headers=headers, check_cache=False).parse()
                self.assertEqual(detector.all_details['os']['platform'], expected)

    def test_windows_platform_versions_are_compared_numerically(self):
        for version, expected in (
            ('1.0.0', '10'), ('8.0.0', '10'), ('9.0.0', '10'), ('10.0.0', '10'),
            ('11.0.0', '10'), ('12.0.0', '10'), ('13.0.0', '11'), ('14.0.0', '11'),
            ('0.1.0', '7'), ('0.2.0', '8'), ('0.3.0', '8.1'),
        ):
            with self.subTest(version=version):
                detector = DeviceDetector(WINDOWS_UA, headers={
                    'Sec-CH-UA-Platform': 'Windows',
                    'Sec-CH-UA-Platform-Version': version,
                }, check_cache=False).parse()
                self.assertEqual(detector.os_name(), 'Windows')
                self.assertEqual(detector.os_version(), expected)

    def test_malformed_windows_version_does_not_raise(self):
        detector = DeviceDetector(WINDOWS_UA, headers={
            'Sec-CH-UA-Platform': 'Windows', 'Sec-CH-UA-Platform-Version': 'invalid',
        }, check_cache=False).parse()
        self.assertEqual(detector.os_version(), 'invalid')

    def test_explicit_hints_architecture_takes_precedence(self):
        for architecture, bitness, expected in (
            ('arm', '64', 'ARM'), ('x86', '64', 'x64'), ('x86', '32', 'x86'),
        ):
            with self.subTest(architecture=architecture, bitness=bitness):
                detector = DeviceDetector(WINDOWS_UA, headers={
                    'Sec-CH-UA-Arch': architecture, 'Sec-CH-UA-Bitness': bitness,
                }, check_cache=False).parse()
                self.assertEqual(detector.all_details['os']['platform'], expected)

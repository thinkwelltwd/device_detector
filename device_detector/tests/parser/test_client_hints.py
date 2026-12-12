from urllib.parse import unquote
from unittest import TestCase
from unittest.mock import patch
from ..base import ParserBaseTest
from ...parser import OS
from ...device_detector import DeviceDetector
from ...parser.client_hints import ClientHints


# The Python port uses more specific application names and categories.
CLIENT_EXPECTATION_OVERRIDES = {
    ('Telegram', 'mobile app'): {'name': 'Telegram Messenger', 'type': 'messaging'},
    ('YouTube', 'mobile app'): {'type': 'mediaplayer'},
}


class TestClientHints(ParserBaseTest):

    fixture_files = [
        'tests/fixtures/upstream/clienthints.yml',
        'tests/fixtures/upstream/clienthints-app.yml',
    ]

    def test_parsing(self):
        for fixture in self.load_fixtures():
            self.user_agent = unquote(fixture['user_agent'])
            parsed = DeviceDetector(user_agent=self.user_agent, headers=fixture['headers']).parse()
            parsed_data = parsed.all_details

            # Skip checking the "device" section since
            # we're not ss interested in device specifics.
            for section in ('os', 'client'):
                expected = dict(fixture.get(section) or {})
                if section == 'client':
                    expected.update(CLIENT_EXPECTATION_OVERRIDES.get(
                        (expected.get('name'), expected.get('type')), {}
                    ))
                extracted = parsed_data.get(section) or {}

                for k, expected_value in expected.items():
                    if k in {'engine', 'version', 'engine_version'}:
                        continue

                    extracted_value = None if extracted.get(k) == 'Unknown' else extracted.get(k)

                    # Consider names valid if they vary only by spacing
                    if k == 'name' and extracted_value:
                        if (
                            extracted_value != expected_value
                            and extracted_value.replace(' ', '') == expected_value.replace(' ', '')
                        ):
                            continue

                    self.assertEqual(
                        expected_value,
                        extracted_value,
                        msg=f'Section: {section!r}. '
                            f'Key: {k!r}. '
                            f'Expected: {expected_value!r}. '
                            f'Actual: {extracted_value!r}. '
                            f'User agent: {self.user_agent!r}',
                    )

    def test_headers(self):
        headers = {
            'sec-ch-ua' : '"Opera";v="83", " Not;A Brand";v="99", "Chromium";v="98"',
            'sec-ch-ua-mobile' : '?0',
            'sec-ch-ua-platform' : 'Windows',
            'sec-ch-ua-platform-version': '14.0.0',
        }
        ch = ClientHints.new(headers)

        self.assertFalse(ch.is_mobile())
        self.assertTrue(ch.is_desktop())
        self.assertEqual(ch.platform, 'Windows')
        self.assertEqual(ch.platform_version, '14.0.0')

        ch_map = {
            'Opera': '83',
            'Chromium': '98',
        }
        self.assertDictEqual(ch_map, ch.client_hints_map)

    def test_headers_http(self):
        headers = {
            'HTTP_SEC_CH_UA_FULL_VERSION_LIST' : '" Not A;Brand";v="99.0.0.0", "Chromium";v="98.0.4758.82", "Opera";v="98.0.4758.82"',
            'HTTP_SEC_CH_UA': '" Not A;Brand";v="99", "Chromium";v="98", "Opera";v="84"',
            'HTTP_SEC_CH_UA_MOBILE' : '?0',
            'HTTP_SEC_CH_UA_MODEL' : 'DN2103',
            'HTTP_SEC_CH_UA_PLATFORM' : 'Ubuntu',
            'HTTP_SEC_CH_UA_PLATFORM_VERSION': '3.7',
            'HTTP_SEC_CH_UA_FULL_VERSION': '98.0.14335.105',
        }
        ch = ClientHints.new(headers)

        self.assertFalse(ch.is_mobile())
        self.assertTrue(ch.is_desktop())
        self.assertEqual(ch.platform, 'Ubuntu')
        self.assertEqual(ch.platform_version, '3.7')
        self.assertEqual(ch.model, 'DN2103')

        ch_map = {
            'Opera': '98.0.4758.82',
            'Chromium': '98.0.4758.82',
        }
        self.assertDictEqual(ch_map, ch.client_hints_map)

    def test_os(self):

        fixtures = [
            {
                'user_agent': 'Mozilla/5.0 (Windows NT 10.0; WOW64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36 OPR/83.0.4254.27',
                'headers': {
                    'sec-ch-ua': '"Opera";v="83", " Not;A Brand";v="99", "Chromium";v="98"',
                    'sec-ch-ua-mobile': '?0',
                    'sec-ch-ua-platform': 'Windows',
                    'sec-ch-ua-platform-version': '14.0.0',
                },
                'os': {
                    'name': 'Windows',
                    'short_name': 'WIN',
                    'version': '11',
                    'family': 'Windows',
                },
            },
            {
                'user_agent': '',
                'headers': {
                    'Sec-CH-UA': '"AvastSecureBrowser";v="6.6.0", " Not A;Brand";v="99.0.0.0", "Chromium";v="98.0.4758.101"',
                    'Sec-CH-UA-Platform': 'Android',
                    'Sec-CH-UA-Mobile': '?1',
                    'Sec-CH-UA-Full-Version': '6.6.0',
                    'Sec-CH-UA-Platform-Version': '11',
                    'Sec-CH-UA-Arch': '[arm64-v8a, armeabi-v7a, armeabi]',
                    'Sec-CH-Prefers-Color-Scheme': 'light',
                },
                'os': {
                    'name': 'Android',
                    'version': '11',
                    'platform': 'ARM',
                },
            },
        ]

        for fixture in fixtures:
            self.user_agent = unquote(fixture.pop('user_agent'))
            expect = fixture['os']

            ch = ClientHints.new(fixture['headers'])
            parsed = OS(self.user_agent, ch).parse()

            data = parsed.ua_data

            for key, value in expect.items():
                self.assertEqual(
                    str(expect[key]),
                    str(data.get(key)),
                    field=key,
                )

    def test_secondary_client_data(self):
        headers = {
            'Sec-Ch-Ua-Mobile': '?1',
            'X-Requested-With': 'co.heretofore.unknown.application.id',
        }
        ua = 'Mozilla/5.0 (Linux; Android 13; Pixel 6a Build/TQ3A.230901.001; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/131.0.6778.200 Mobile Safari/537.36 (Mobile; afma-sdk-a-v260480999.252530000.1)'

        dd = DeviceDetector(ua, headers=headers).parse()

        self.assertEqual(dd.all_details['client']['name'], 'Chrome Webview')

        self.assertEqual(
            dd.preferred_client_name(),
            headers['X-Requested-With'],
            msg='App ID should override generic browser name',
        )


class TestClientHintsAssertions(TestCase):
    def check_fixture(self, expected, actual):
        case = TestClientHints('test_parsing')
        fixture = {'user_agent': 'test', 'headers': {}, **expected}
        with (
            patch.object(case, 'load_fixtures', return_value=[fixture]),
            patch(__name__ + '.DeviceDetector') as detector,
        ):
            detector.return_value.parse.return_value.all_details = actual
            case.test_parsing()

    def test_incorrect_client_and_os_values_are_rejected(self):
        for expected, actual in (
            ({'client': {'name': 'Chrome'}}, {'client': {'name': 'Incorrect browser'}}),
            ({'client': {'type': 'browser'}}, {'client': {'type': 'mobile app'}}),
            ({'os': {'name': 'Windows'}}, {'os': {'name': 'Android'}}),
        ):
            with self.subTest(expected=expected), self.assertRaises(AssertionError):
                self.check_fixture(expected, actual)

    def test_port_specific_names_and_types_are_still_checked(self):
        for name, actual in (
            ('Telegram', {'name': 'Telegram Messenger', 'type': 'messaging'}),
            ('YouTube', {'name': 'YouTube', 'type': 'mediaplayer'}),
        ):
            with self.subTest(name=name):
                expected = {'client': {'name': name, 'type': 'mobile app'}}
                self.check_fixture(expected, {'client': actual})
                with self.assertRaises(AssertionError):
                    self.check_fixture(expected, {'client': {**actual, 'type': 'wrong'}})

    def test_ccleaner_browser_hint_is_not_an_antivirus(self):
        ua = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
              '(KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36')
        browser = DeviceDetector(ua, headers={
            'Sec-CH-UA': '"CCleaner Browser";v="98.0.14335.105"'
        }, check_cache=False).parse()
        self.assertEqual(browser.client_type(), 'browser')
        updater = DeviceDetector('CCleaner Update Agent', check_cache=False).parse()
        self.assertEqual(updater.client_type(), 'av')

    def test_chrome_os_arm_user_agent_is_not_filtered_out(self):
        ua = ('Mozilla/5.0 (X11; CrOS armv7l 13597.84.0) AppleWebKit/537.36 '
              '(KHTML, like Gecko) Chrome/92.0.4515.98 Safari/537.36')
        for headers in ({}, {'Sec-CH-UA-Platform': 'Linux',
                            'Sec-CH-UA-Platform-Version': '13597.84.0'}):
            with self.subTest(headers=headers):
                detector = DeviceDetector(ua, headers=headers, check_cache=False).parse()
                self.assertEqual(detector.os_name(), 'Chrome OS')

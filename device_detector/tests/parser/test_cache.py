from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch

from ..base import ParserBaseTest
from ...device_detector import DeviceDetector
from ...device_detector import lookup_user_agent


UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/80.0.3987.162 Safari/537.36')


class TestCacheIsolation(TestCase):
    def setUp(self):
        lookup_user_agent.cache_clear()
        self.addCleanup(lookup_user_agent.cache_clear)

    def test_construction_preserves_existing_result(self):
        first = DeviceDetector(UA).parse()
        expected = deepcopy(first.all_details)
        second = DeviceDetector(UA)
        self.assertIsNot(first, second)
        self.assertEqual(first.all_details, expected)
        self.assertEqual(second.client_name(), '')

    def test_repeated_parse_reuses_cached_work(self):
        first = DeviceDetector(UA).parse()
        with patch.object(DeviceDetector, 'parse_client', side_effect=AssertionError('reparsed')):
            second = DeviceDetector(UA).parse()
        self.assertEqual(second.all_details, first.all_details)
        self.assertGreaterEqual(lookup_user_agent.cache_info().hits, 1)

    def test_nested_results_and_parsers_are_independent(self):
        first = DeviceDetector(UA).parse()
        second = DeviceDetector(UA).parse()
        expected = deepcopy(second.all_details)
        first.all_details['client']['name'] = 'Changed'
        first.client.secondary_client['name'] = 'Changed'
        first.os.ua_data['name'] = 'Changed'
        third = lookup_user_agent(UA).parse()
        self.assertEqual(second.all_details, expected)
        self.assertEqual(third.all_details, expected)
        self.assertNotIn('name', second.client.secondary_client)
        self.assertIs(second.client.ua_data, second.all_details['client'])

    def test_client_hints_are_independent(self):
        headers = {'Sec-CH-UA': '"Brave";v="139"'}
        first = DeviceDetector(UA, headers=headers).parse()
        headers['Sec-CH-UA'] = '"Opera";v="120"'
        second = DeviceDetector(UA, headers={'Sec-CH-UA': '"Brave";v="139"'}).parse()
        first.client_hints.client_hints_map['Brave'] = 'changed'
        self.assertEqual(second.client_hints.client_hints_map['Brave'], '139')
        self.assertEqual(first.headers['Sec-CH-UA'], '"Brave";v="139"')
        self.assertIs(second.client.client_hints, second.client_hints)

    def test_overlapping_callers_have_independent_results(self):
        DeviceDetector(UA).parse()
        with ThreadPoolExecutor(max_workers=4) as executor:
            detectors = list(executor.map(lambda _: DeviceDetector(UA).parse(), range(8)))
        self.assertEqual(len({id(detector) for detector in detectors}), 8)
        for detector in detectors:
            self.assertEqual(detector.client_name(), 'Chrome')

    def test_check_cache_false_bypasses_cache(self):
        DeviceDetector(UA, check_cache=False).parse()
        self.assertEqual(lookup_user_agent.cache_info().currsize, 0)

    def test_cached_parsing_does_not_decode_the_user_agent_twice(self):
        for ua in (UA.replace('/', '%252F'), UA.replace('/', '%2F'), 'Some%252F1.0'):
            with self.subTest(ua=ua):
                cached = DeviceDetector(ua).parse()
                direct = DeviceDetector(ua, check_cache=False).parse()
                self.assertEqual(cached.all_details, direct.all_details)


class TestCache(ParserBaseTest):
    """
    Values should remain the same on multiple runs when
    the parsing on followup runs pulls from cached values.
    """

    def test_is_bot(self):
        ua = "Mozilla/5.0 (compatible; CloudFlare-AlwaysOnline/1.0; +http://www.cloudflare.com/always-online) AppleWebKit/534.34"

        first_run = DeviceDetector(ua).parse()
        self.assertTrue(first_run.is_bot())

        second_run = DeviceDetector(ua).parse()
        self.assertTrue(second_run.is_bot())

    def test_device(self):
        ua = "Mozilla/5.0 (Linux; U; Android 2.3.3; ja-jp; COOLPIX S800c Build/CP01_WW) AppleWebKit/533.1 (KHTML, like Gecko) Version/4.0 Mobile Safari/533.1"

        first_run = DeviceDetector(ua).parse()
        self.assertEqual(first_run.device_type(), 'camera')
        self.assertEqual(first_run.device_brand(), 'Nikon')

        second_run = DeviceDetector(ua).parse()
        self.assertEqual(second_run.device_type(), 'camera')
        self.assertEqual(second_run.device_brand(), 'Nikon')

    def test_client(self):
        ua = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.162 Safari/537.36"

        first_run = DeviceDetector(ua).parse()
        self.assertEqual(first_run.client_name(), 'Chrome')
        self.assertEqual(first_run.client_version(), '80.0.3987.162')

        second_run = DeviceDetector(ua).parse()
        self.assertEqual(second_run.client_name(), 'Chrome')
        self.assertEqual(second_run.client_version(), '80.0.3987.162')

    def test_os(self):
        ua = "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:74.0) Gecko/20100101 Firefox/74.0"

        first_run = DeviceDetector(ua).parse()
        self.assertEqual(first_run.os_name(), 'Ubuntu')

        second_run = DeviceDetector(ua).parse()
        self.assertEqual(second_run.os_name(), 'Ubuntu')


__all__ = [
    'TestCache',
]

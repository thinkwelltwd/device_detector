from unittest import TestCase

from device_detector import DeviceDetector, lookup_user_agent
from device_detector.settings import HashHints


UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/80.0.3987.162 Safari/537.36')


class TestHashHints(TestCase):
    def setUp(self):
        lookup_user_agent.cache_clear()
        self.addCleanup(lookup_user_agent.cache_clear)

    def test_key_value_associations_are_preserved(self):
        first = {'Sec-CH-UA-Platform': 'Android', 'Sec-CH-UA-Model': 'Linux'}
        second = {'Sec-CH-UA-Platform': 'Linux', 'Sec-CH-UA-Model': 'Android'}
        self.assertNotEqual(HashHints(first), HashHints(second))
        lookup_user_agent(UA, headers=first)
        cached = lookup_user_agent(UA, headers=second)
        fresh = DeviceDetector(UA, headers=second, check_cache=False).parse()
        self.assertEqual(cached.os_name(), fresh.os_name())
        self.assertEqual(cached.device_model(), fresh.device_model())

    def test_structured_browser_hints_are_part_of_the_cache_key(self):
        for key in ('brands', 'fullVersionList'):
            with self.subTest(key=key):
                first = {key: [{'brand': 'Brave', 'version': '139'}]}
                second = {key: [{'brand': 'Opera', 'version': '120'}]}
                self.assertNotEqual(HashHints(first), HashHints(second))
                self.assertEqual(lookup_user_agent(UA, headers=first).client_name(), 'Brave')
                self.assertEqual(lookup_user_agent(UA, headers=second).client_name(), 'Opera')

    def test_mapping_order_and_ordinary_dictionary_equality(self):
        first = HashHints({'a': '1', 'b': '2'})
        second = HashHints({'b': '2', 'a': '1'})
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertEqual(first, {'b': '2', 'a': '1'})
        self.assertNotEqual(first, None)

    def test_mixed_values_and_nested_containers_are_hashable(self):
        first = HashHints({'integer': 1, 'string': '2', 'nested': [{'a': ('x', 3)}],
                           'form_factors': {'Tablet', 'Mobile'}})
        second = HashHints({'form_factors': frozenset({'Mobile', 'Tablet'}),
                            'nested': [{'a': ('x', 3)}], 'string': '2', 'integer': 1})
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))

    def test_external_nested_mutations_do_not_change_the_key(self):
        headers = {'brands': [{'brand': 'Brave', 'version': '139'}]}
        hints = HashHints(headers)
        before = hash(hints)
        headers['brands'][0]['brand'] = 'Opera'
        self.assertEqual(hash(hints), before)
        self.assertEqual(hints['brands'][0]['brand'], 'Brave')

    def test_mutating_one_detector_headers_does_not_corrupt_cached_keys(self):
        headers = {'brands': [{'brand': 'Brave', 'version': '139'}]}
        first = DeviceDetector(UA, headers=headers).parse()
        first.headers['brands'][0]['brand'] = 'Opera'
        hits = lookup_user_agent.cache_info().hits
        second = DeviceDetector(UA, headers=headers).parse()
        self.assertEqual(second.client_name(), 'Brave')
        self.assertGreater(lookup_user_agent.cache_info().hits, hits)

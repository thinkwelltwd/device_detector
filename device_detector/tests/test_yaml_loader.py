from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import ryaml

from device_detector import yaml_loader


class TestYamlLoader(TestCase):
    """
    Exercise safe YAML loading from source files and packaged resources.
    """

    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.payload = (
            "- name: 'Browser \N{SNOWMAN}'\n"
            "  regex: 'Browser/(?P<version>\\d+\\.\\d+)'\n"
            "  version: '1.0'\n"
        )
        self.expected = [{
            'name': 'Browser \N{SNOWMAN}',
            'regex': r'Browser/(?P<version>\d+\.\d+)',
            'version': '1.0'
        }]

    def test_loads_unicode_and_regexes_from_utf8_file(self):
        path = self.root / 'fixtures.yml'
        path.write_text(self.payload, encoding='utf-8')

        with patch.object(yaml_loader, 'ROOT', str(self.root)):
            self.assertEqual(yaml_loader._load_from_yaml('fixtures.yml'), self.expected)

    def test_loads_packaged_resource_bytes(self):
        with (
            patch.object(yaml_loader, 'ROOT', str(self.root)),
            patch.object(yaml_loader.device_detector, '__loader__') as package_loader
        ):
            package_loader.get_data.return_value = self.payload.encode('utf-8')

            self.assertEqual(yaml_loader._load_from_yaml('fixtures.yml'), self.expected)
            package_loader.get_data.assert_called_once_with('device_detector/fixtures.yml')

    def test_missing_packaged_resource_keeps_empty_list_fallback(self):
        with (
            patch.object(yaml_loader, 'ROOT', str(self.root)),
            patch.object(yaml_loader.device_detector, '__loader__') as package_loader
        ):
            package_loader.get_data.side_effect = FileNotFoundError

            self.assertEqual(yaml_loader._load_from_yaml('missing.yml'), [])

    def test_preserves_yaml_scalar_and_mapping_key_types(self):
        path = self.root / 'scalars.yml'
        path.write_text(
            "enabled: on\ndisabled: OFF\nmissing: null\nversion: '1.0'\nengines:\n  28: Blink\n",
            encoding='utf-8',
        )
        with patch.object(yaml_loader, 'ROOT', str(self.root)):
            self.assertEqual(yaml_loader._load_from_yaml('scalars.yml'), {
                'enabled': True, 'disabled': False, 'missing': None,
                'version': '1.0', 'engines': {28: 'Blink'},
            })

    def test_malformed_yaml_is_rejected(self):
        payload = 'key: [unterminated'
        path = self.root / 'malformed.yml'
        path.write_text(payload, encoding='utf-8')
        with (
            patch.object(yaml_loader, 'ROOT', str(self.root)),
            self.assertRaises(ryaml.ParserError),
        ):
            yaml_loader._load_from_yaml('malformed.yml')

        with (
            patch.object(yaml_loader, 'ROOT', str(self.root)),
            patch.object(yaml_loader.device_detector, '__loader__') as package_loader,
        ):
            package_loader.get_data.return_value = payload.encode('utf-8')
            with self.assertRaises(ryaml.ParserError):
                yaml_loader._load_from_yaml('packaged-malformed.yml')

    def test_python_object_tags_are_rejected(self):
        payload = '!!python/object/apply:builtins.str [unsafe]'
        path = self.root / 'unsafe.yml'
        path.write_text(payload, encoding='utf-8')
        with (
            patch.object(yaml_loader, 'ROOT', str(self.root)),
            self.assertRaises(ryaml.ConstructorError),
        ):
            yaml_loader._load_from_yaml('unsafe.yml')

        with (
            patch.object(yaml_loader, 'ROOT', str(self.root)),
            patch.object(yaml_loader.device_detector, '__loader__') as package_loader,
        ):
            package_loader.get_data.return_value = payload.encode('utf-8')
            with self.assertRaises(ryaml.ConstructorError):
                yaml_loader._load_from_yaml('packaged-unsafe.yml')

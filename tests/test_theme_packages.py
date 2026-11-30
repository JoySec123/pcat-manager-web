#!/usr/bin/env python3

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))

import advanced_themes


VALID = {
    'display_template': {
        'bg_color': [0, 10, 2],
        'elements': {
            'page0': [
                {'type': 'text', 'data_key': 'PUBLIC_IP', 'position': {'x': 1, 'y': 1}, 'enable': 1},
            ],
        },
    },
    'custom_metrics': {'sources': []},
}


class ThemePackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        advanced_themes.USER_THEME_DIR = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_upload_list_read_export_and_delete(self):
        item = advanced_themes.save_user_theme('matrix-custom.json', json.dumps(VALID).encode())
        self.assertEqual(item['key'], 'matrix_custom')
        self.assertTrue(item['custom'])
        self.assertEqual(advanced_themes.get_user_theme(item['key']), VALID)
        self.assertEqual(len(advanced_themes.list_user_themes()), 1)
        self.assertTrue(os.path.isfile(advanced_themes.user_theme_path(item['key'])))
        advanced_themes.delete_user_theme(item['key'])
        self.assertEqual(advanced_themes.list_user_themes(), [])

    def test_legacy_location_sources_are_migrated(self):
        config = {
            'custom_metrics': {'sources': [
                {'config': {'url': 'http://ip-api.com/json/?lang=zh-CN', 'interval': 300}},
                {'config': {'url': 'https://example.com', 'interval': 30}},
            ]},
        }
        self.assertTrue(advanced_themes.migrate_location_sources(config))
        sources = config['custom_metrics']['sources']
        self.assertEqual(sources[0]['config']['url'], 'https://ipinfo.io/json')
        self.assertEqual(sources[0]['config']['interval'], 900)
        self.assertEqual(sources[1]['config']['interval'], 30)
        self.assertFalse(advanced_themes.migrate_location_sources(config))

    def test_invalid_json_and_schema_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'invalid JSON'):
            advanced_themes.save_user_theme('bad.json', b'{')
        with self.assertRaisesRegex(ValueError, 'display_template.elements'):
            advanced_themes.save_user_theme('bad.json', b'{}')

    def test_invalid_names_and_builtin_collisions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'reserved'):
            advanced_themes.save_user_theme('matrix.json', json.dumps(VALID).encode())
        with self.assertRaisesRegex(ValueError, 'filename'):
            advanced_themes.save_user_theme('../escape.json', json.dumps(VALID).encode())

    def test_oversize_package_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'too large'):
            advanced_themes.save_user_theme('large.json', b' ' * (advanced_themes.MAX_THEME_BYTES + 1))

    def test_builtin_cannot_be_deleted(self):
        with self.assertRaisesRegex(ValueError, 'built-in'):
            advanced_themes.delete_user_theme('matrix')


if __name__ == '__main__':
    unittest.main()

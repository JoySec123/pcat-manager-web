#!/usr/bin/env python3

import base64
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))

import background


PNG_1X1 = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='
)


class BackgroundTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, 'background.png')

    def tearDown(self):
        self.tmp.cleanup()

    def test_valid_png_is_saved(self):
        with patch.object(background, 'BACKGROUND_PATH', self.path):
            background.save_background(PNG_1X1)
            self.assertTrue(os.path.isfile(self.path))

    def test_background_url_changes_when_file_is_replaced(self):
        with patch.object(background, 'BACKGROUND_PATH', self.path):
            background.save_background(PNG_1X1)
            first = background.background_url()
            os.utime(self.path, (1700000000, 1700000000))
            second = background.background_url()
            self.assertIn('?v=', first)
            self.assertNotEqual(first, second)

    def test_component_opacity_is_independent(self):
        with patch.object(background.pcat_config, 'get_user_config_key', side_effect=lambda key, fallback: fallback), \
             patch.object(background.pcat_config, 'set_user_config_key') as save:
            self.assertEqual(background.component_opacity(), 88)
            background.set_component_opacity(72)
            save.assert_called_with(background.COMPONENT_KEY, 72)

    def test_invalid_image_is_rejected_without_file(self):
        with patch.object(background, 'BACKGROUND_PATH', self.path):
            with self.assertRaises(ValueError):
                background.save_background(b'not an image')
            self.assertFalse(os.path.exists(self.path))

    def test_oversize_upload_is_rejected(self):
        with patch.object(background, 'BACKGROUND_PATH', self.path):
            with self.assertRaises(ValueError):
                background.save_background(b'x' * (background.MAX_BACKGROUND_BYTES + 1))

    def test_opacity_is_clamped_and_validated(self):
        self.assertEqual(background.parse_opacity('42'), 42)
        self.assertEqual(background.parse_opacity(0), 0)
        self.assertEqual(background.parse_opacity(100), 100)
        with self.assertRaises(ValueError):
            background.parse_opacity('abc')
        with self.assertRaises(ValueError):
            background.parse_opacity(-1)
        with self.assertRaises(ValueError):
            background.parse_opacity(101)


if __name__ == '__main__':
    unittest.main()

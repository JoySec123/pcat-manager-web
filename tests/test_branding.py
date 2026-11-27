#!/usr/bin/env python3

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))

import oem_config


class BrandingTests(unittest.TestCase):
    def test_custom_photonicat2_branding_takes_precedence(self):
        with patch.object(oem_config.os.path, 'exists', return_value=True):
            self.assertEqual(oem_config.get_logo_uri(), '/static/pcat2-logo.png')
            self.assertEqual(oem_config.get_text_logo_uri(), '/static/pcat2-logo.png')
            self.assertEqual(oem_config.get_favicon_uri(32), '/static/pcat2-favicon-32.png')
            self.assertEqual(oem_config.get_favicon_uri('ico'), '/static/pcat2-favicon.ico')

    def test_base_template_uses_custom_favicon_on_photonicat2(self):
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
        with open(os.path.join(root, 'app/templates/_base.html'), encoding='utf-8') as source:
            template = source.read()
        self.assertIn('{% if is_photonicat2 %}', template)
        self.assertIn('/static/pcat2-favicon-32.png', template)

    def test_legacy_favicon_is_also_the_photonicat2_icon(self):
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
        with open(os.path.join(root, 'app/static/favicon.ico'), 'rb') as legacy:
            legacy_bytes = legacy.read()
        with open(os.path.join(root, 'app/static/pcat2-favicon.ico'), 'rb') as custom:
            custom_bytes = custom.read()
        self.assertEqual(legacy_bytes, custom_bytes)
        with open(os.path.join(root, 'app/templates/login.html'), encoding='utf-8') as source:
            login = source.read()
        self.assertIn('/static/favicon.ico?v={{ cache_bust_version }}', login)


if __name__ == '__main__':
    unittest.main()

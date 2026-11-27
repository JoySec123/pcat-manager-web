#!/usr/bin/env python3

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
sys.modules['pcat_util.pcat_logger'] = MagicMock()
sys.modules['pcat_util.hardware_util'] = MagicMock()

import app


class PublicIpTests(unittest.TestCase):
    def test_reachable_fallbacks_are_tried_before_legacy_services(self):
        captured = {}
        with patch.object(app.pcat_config, 'get_user_config_key', return_value={}), \
             patch.object(app.oem_config, 'get_ip_check_urls', return_value=[]), \
             patch.object(app, '_fetch_public_ip', side_effect=lambda sources, headers, want_v6: captured.setdefault('sources', sources) and ''):
            app.get_wan_ip()
        self.assertEqual([item['url'] for item in captured['sources'][:2]], [
            'https://checkip.amazonaws.com',
            'https://ipinfo.io/ip',
        ])


if __name__ == '__main__':
    unittest.main()

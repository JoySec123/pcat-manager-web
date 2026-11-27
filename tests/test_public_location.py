#!/usr/bin/env python3

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))


class PublicLocationTests(unittest.TestCase):
    def setUp(self):
        self.module_patch = patch.dict('sys.modules', {
            'pcat_logger': MagicMock(), 'pcat_config': MagicMock(), 'serial': MagicMock(),
            'pcat_util.user_auth': MagicMock(), 'pcat_util.pcat_logger': MagicMock(),
            'pcat_util.command_parser': MagicMock(), 'pcat_util.hardware_util': MagicMock(),
            'pcat_util.isp_dict': MagicMock(), 'pcat_util.lxc_manager': MagicMock(),
            'pc_socket_client': MagicMock(), 'pc_terminal': MagicMock(),
            'pc_modem_client': MagicMock(), 'pc_sms_client': MagicMock(),
            'pc_screen_client': MagicMock(), 'app': MagicMock(),
            'flask': MagicMock(), 'flask_socketio': MagicMock(),
        })
        self.module_patch.start()
        import pcat_manager_web
        self.module = pcat_manager_web
        self.module._public_location_cache = {'timestamp': 0.0, 'value': ''}

    def tearDown(self):
        self.module_patch.stop()

    def test_location_is_real_and_cached(self):
        response = MagicMock(ok=True)
        response.json.return_value = {'city': 'Huangzhou', 'region': 'Hubei', 'country': 'CN'}
        with patch.object(self.module.requests, 'get', return_value=response) as get:
            self.assertEqual(self.module.public_ip_location(), 'Huangzhou, Hubei, CN')
            self.assertEqual(self.module.public_ip_location(), 'Huangzhou, Hubei, CN')
            self.assertEqual(get.call_count, 1)


if __name__ == '__main__':
    unittest.main()

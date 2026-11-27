#!/usr/bin/env python3

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
sys.modules['pcat_util.pcat_logger'] = MagicMock()
sys.modules['pcat_util.hardware_util'] = MagicMock()

import app


class WwanInterfaceTests(unittest.TestCase):
    def test_modemmanager_wwan_is_recognized(self):
        with patch.object(app, '_openwrt_uci_show_dict', return_value={
            'network.wwan.proto': 'modemmanager',
        }), patch.object(app, '_openwrt_ubus_call', side_effect=lambda obj, method: {
            'up': obj == 'network.interface.wwan',
        }), patch.object(app.subprocess, 'check_output', side_effect=OSError):
            self.assertTrue(app.is_wwan_interface_enabled())

    def test_explicit_modemmanager_disable_wins(self):
        with patch.object(app, '_openwrt_uci_show_dict', return_value={
            'network.wwan.disabled': '1',
        }), patch.object(app, '_openwrt_ubus_call', return_value={'up': True}):
            self.assertFalse(app.is_wwan_interface_enabled())


if __name__ == '__main__':
    unittest.main()

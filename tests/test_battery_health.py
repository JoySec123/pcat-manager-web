#!/usr/bin/env python3

import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))


class BatteryHealthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module_patch = patch.dict('sys.modules', {
            'pcat_logger': MagicMock(),
            'pcat_config': MagicMock(),
            'serial': MagicMock(),
            'pcat_util.user_auth': MagicMock(),
            'pcat_util.pcat_logger': MagicMock(),
            'pcat_util.command_parser': MagicMock(),
            'pcat_util.hardware_util': MagicMock(),
            'pcat_util.isp_dict': MagicMock(),
            'pcat_util.lxc_manager': MagicMock(),
            'pc_socket_client': MagicMock(),
            'pc_terminal': MagicMock(),
            'pc_modem_client': MagicMock(),
            'pc_sms_client': MagicMock(),
            'pc_screen_client': MagicMock(),
            'app': MagicMock(),
            'flask': MagicMock(),
            'flask_socketio': MagicMock(),
        })
        cls.module_patch.start()
        import pcat_manager_web
        cls.module = pcat_manager_web

    @classmethod
    def tearDownClass(cls):
        cls.module_patch.stop()

    def client(self, **changes):
        values = {
            'battery_health_pct_mcu': None,
            'battery_full_charge_seen': None,
            'battery_proto_ver': 6,
            'battery_capacity_learned': False,
            'battery_full_capacity': None,
            'battery_nominal_capacity': None,
        }
        values.update(changes)
        return SimpleNamespace(**values)

    def test_uses_mcu_measured_health(self):
        client = self.client(battery_health_pct_mcu=96)
        self.assertEqual(self.module.battery_health_percentage(client), 96)

    def test_withholds_health_until_a_full_charge_was_seen(self):
        client = self.client(
            battery_health_pct_mcu=96,
            battery_full_charge_seen=False,
            battery_capacity_learned=True,
            battery_full_capacity=6500,
            battery_nominal_capacity=6800,
        )
        self.assertIsNone(self.module.battery_health_percentage(client))

    def test_derives_health_for_legacy_mcu_after_learning(self):
        client = self.client(
            battery_proto_ver=5,
            battery_capacity_learned=True,
            battery_full_capacity=6528,
            battery_nominal_capacity=6800,
        )
        self.assertEqual(self.module.battery_health_percentage(client), 96.0)


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""App must start with both OpenWrt and iStoreOS uname formats."""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
sys.modules['pcat_util.pcat_logger'] = MagicMock()
sys.modules['pcat_util.hardware_util'] = MagicMock()

import app


class AppKernelDateTests(unittest.TestCase):
    def construct_app(self, version):
        outputs = {
            ('uname', '-r'): '6.12.112\n',
            ('uname', '-v'): version + '\n',
        }
        with patch.object(app.App, 'get_board_info', return_value={}), \
             patch.object(app.subprocess, 'check_output', side_effect=lambda args, encoding: outputs[tuple(args)]), \
             patch.object(app.network_stats, 'NetworkStats'), \
             patch.object(app.pcat_config, 'get_user_config_key', side_effect=lambda key, fallback: fallback):
            return app.App()

    def test_istoreos_uname_without_preempt(self):
        instance = self.construct_app('#0 SMP Thu Nov 5 09:18:56 2026')
        self.assertEqual(instance.board_info['kernel'], '6.12.112 - Nov 5 2026')

    def test_openwrt_uname_with_preempt(self):
        instance = self.construct_app('#0 SMP PREEMPT Wed Jul 2 09:59:17 2025')
        self.assertEqual(instance.board_info['kernel'], '6.12.112 - Jul 2 2025')


if __name__ == '__main__':
    unittest.main()

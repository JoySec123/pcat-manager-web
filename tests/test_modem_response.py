#!/usr/bin/env python3
"""Queued modem responses must reach their parsers with or without AT echo."""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
with patch.dict('sys.modules', {
    'serial': MagicMock(),
    'app': MagicMock(),
    'pcat_util.pcat_logger': MagicMock(),
    'pcat_util.hardware_util': MagicMock(),
}):
    from pc_modem_client import _normalize_response_echo, _infer_sim_state_from_mmcli


class ModemResponseEchoTests(unittest.TestCase):
    def test_missing_echo_is_restored_for_dispatch(self):
        response = b'+CCID: 89860012345678901234\r\nOK\r\n'
        self.assertEqual(
            _normalize_response_echo(response, 'AT+CCID'),
            b'AT+CCID\r\r\n+CCID: 89860012345678901234\r\nOK\r\n')

    def test_existing_echo_is_not_duplicated(self):
        response = b'AT+CIMI\r\n460001234567890\r\nOK\r\n'
        self.assertEqual(_normalize_response_echo(response, 'AT+CIMI'), response)

    def test_leading_crlf_does_not_shift_ati_fields(self):
        response = b'\r\nQuectel\r\nRM520N-GL\r\nRevision: RM520NGLAAR03A03M4G\r\nOK\r\n'
        self.assertEqual(
            _normalize_response_echo(response, 'ATI'),
            b'ATI\r\r\nQuectel\r\nRM520N-GL\r\nRevision: RM520NGLAAR03A03M4G\r\nOK\r\n')


class ModemManagerSimStateTests(unittest.TestCase):
    def test_active_sim_is_ready_even_when_modem_is_disabled(self):
        output = '''modem.generic.state: disabled
modem.generic.sim: /org/freedesktop/ModemManager1/SIM/0
'''
        self.assertEqual(_infer_sim_state_from_mmcli(output), 'ready')

    def test_connected_sim_is_ready(self):
        output = '''modem.generic.state: connected
modem.generic.sim: /org/freedesktop/ModemManager1/SIM/0
'''
        self.assertEqual(_infer_sim_state_from_mmcli(output), 'ready')

    def test_missing_sim_is_absent(self):
        output = '''modem.generic.state: failed
modem.generic.state-failed-reason: sim-missing
modem.generic.sim: /
'''
        self.assertEqual(_infer_sim_state_from_mmcli(output), 'absent')


if __name__ == '__main__':
    unittest.main()

import os
import select
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

sys.modules['serial'] = types.ModuleType('serial')
sys.modules['serial'].Serial = MagicMock()

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))

import pysms_tool
from pysms_tool import SMSTool

pysms_tool.select = select


class SmsSendFallbackTests(unittest.TestCase):
    def make_tool(self):
        tool = SMSTool.__new__(SMSTool)
        tool.debug = False
        tool._external_serial = True
        tool.serial_port = MagicMock()
        tool._open_serial = MagicMock()
        tool._close_serial = MagicMock()
        return tool

    def test_prompt_timeout_falls_back_to_text_mode(self):
        tool = self.make_tool()
        tool._send_sms_pdu_mode = MagicMock(return_value=(False, {
            'success': False,
            'method': 'PDU',
            'error': "Modem did not send '>' prompt for PDU input",
        }))
        tool._send_sms_text_mode = MagicMock(return_value=(True, {
            'success': True,
            'method': 'Text',
            'error': None,
        }))
        self.assertTrue(tool.send_sms('10086', '流量'))
        tool._send_sms_text_mode.assert_called_once()
        self.assertEqual(tool.last_status['method'], 'Text')

    def test_prompt_is_detected_without_a_newline(self):
        tool = self.make_tool()
        tool.serial_port.read = MagicMock(side_effect=[b'\r', b'\n', b'>'])
        with patch('pysms_tool.select.select', create=True, return_value=([tool.serial_port], [], [])):
            self.assertEqual(tool._wait_for_prompt(1), '\r\n>')
        self.assertEqual(tool.serial_port.read.call_count, 3)

    def test_prompt_wait_honors_the_deadline(self):
        tool = self.make_tool()
        with patch('pysms_tool.select.select', create=True, return_value=([], [], [])):
            self.assertIsNone(tool._wait_for_prompt(1))
        tool.serial_port.read.assert_not_called()

    def test_other_modem_errors_do_not_retry(self):
        tool = self.make_tool()
        tool._send_sms_pdu_mode = MagicMock(return_value=(False, {
            'success': False,
            'method': 'PDU',
            'error': '+CMS ERROR: 301',
        }))
        tool._send_sms_text_mode = MagicMock()
        self.assertFalse(tool.send_sms('10086', '流量'))
        tool._send_sms_text_mode.assert_not_called()
        self.assertEqual(tool.last_status['error'], '+CMS ERROR: 301')


if __name__ == '__main__':
    unittest.main()

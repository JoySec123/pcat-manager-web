import os
import sys
import types
import unittest
from unittest.mock import MagicMock

sys.modules['serial'] = types.ModuleType('serial')
sys.modules['serial'].Serial = MagicMock()

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))

from pysms_tool import SMSTool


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

import os
import sys
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))

import cell_advanced as cell


NR = '+QENG: "servingcell","NOCONN","NR5G-SA","TDD",460,00,600C3D001,886,180646,627264,78,12,-95,-11,7,1,25\r\nOK'
LTE = '+QENG: "neighbourcell intra","LTE",1234,321,-91,-12,5,0,0,0,0\r\nOK'
SERVING_LTE = '+QENG: "servingcell","NOCONN","LTE","FDD",460,00,ABC,321,1,1234,3,5,-90,-10,8,0,0\r\nOK'
QSCAN = ('+QSCAN: "LTE",460,00,1234,321,-90,-10,8,0\r\n'
         '+QSCAN: "LTE",460,00,1235,322,-85,-11,9,0\r\n'
         '+QSCAN: "NR5G",460,00,504990,299,-86,-10,17,0,14D81302B,4FDF00,52\r\nOK')


class CellAdvancedTests(unittest.TestCase):
    def test_serving_nr(self):
        rows = cell.parse_qeng(NR, True)
        self.assertEqual(rows[0], {
            'rat': 'NR', 'band': 'N78', 'arfcn': 627264, 'pci': 886,
            'rsrp': -95, 'rsrq': -11, 'sinr': 7, 'scs': 1, 'is_serving': True})

    def test_serving_lte_uses_earfcn_band_mapping(self):
        rows = cell.parse_qeng(SERVING_LTE, True)
        self.assertEqual(rows[0]['rat'], 'LTE')
        self.assertEqual(rows[0]['band'], 'B3')
        self.assertEqual(rows[0]['arfcn'], 1234)
        self.assertEqual(rows[0]['pci'], 321)

    def test_neighbour_lte(self):
        rows = cell.parse_qeng(LTE, False)
        self.assertEqual((rows[0]['rat'], rows[0]['band'], rows[0]['arfcn'], rows[0]['pci']),
                         ('LTE', 'B3', 1234, 321))
        self.assertEqual((rows[0]['rsrp'], rows[0]['rsrq'], rows[0]['sinr']),
                         (-91, -12, 5))
        self.assertFalse(rows[0]['is_serving'])

    def test_parse_qscan_cells(self):
        rows = cell.parse_qscan(QSCAN)
        self.assertEqual((rows[1]['rat'], rows[1]['arfcn'], rows[1]['pci']),
                         ('LTE', 1235, 322))
        self.assertEqual((rows[2]['band'], rows[2]['rsrp'], rows[2]['sinr'], rows[2]['scs']),
                         ('N41', -86, 17, 0))
        self.assertFalse(rows[2]['is_serving'])

    def test_missing_signal_fields_are_none(self):
        text = '+QENG: "neighbourcell intra","LTE",1234,321\r\nOK'
        row = cell.parse_qeng(text, False)[0]
        self.assertIsNone(row['rsrp'])
        self.assertIsNone(row['rsrq'])
        self.assertIsNone(row['sinr'])

    def test_unknown_band_is_not_guessed(self):
        text = '+QENG: "neighbourcell","NR5G",1234,321,-95,-11,7\r\nOK'
        self.assertIsNone(cell.parse_qeng(text, False)[0]['band'])

    def test_errors_are_not_empty_scan_results(self):
        for text in ('', 'ERROR', '+CME ERROR: 3', None):
            with self.assertRaises(cell.CellAdvancedError):
                cell.parse_qeng(text, True)

    def test_response_without_valid_cell_is_an_error(self):
        with self.assertRaises(cell.CellAdvancedError):
            cell.parse_qeng('+QENG: "servingcell","NOCONN","GSM",1,2\r\nOK', True)

    def test_parse_nr_lock_without_state_field(self):
        state = cell._parse_lock('+QNWLOCK: "common/5g",299,504990,30,41\r\nOK', 'NR')
        self.assertEqual(state, {'rat': 'NR', 'arfcn': 504990, 'pci': 299,
                                 'scs': 30, 'band': 41})

    def test_validation_precedes_any_command(self):
        for args in [('GSM', 1, 1), ('LTE', True, 1), ('LTE', -1, 1),
                     ('LTE', 65536, 1), ('NR', 3279166, 1), ('LTE', 1, 1008)]:
            with self.assertRaises(cell.CellAdvancedError):
                cell.validate_lock(*args)
        self.assertEqual(cell.validate_lock('nr', '627264', '886'), ('NR', 627264, 886))


class CellCommandTests(unittest.TestCase):
    def make_client(self, lock_4g=0, lock_5g=0):
        client = MagicMock()
        def at_command(command, timeout=8.0):
            if command == 'AT+QENG="servingcell"':
                return SERVING_LTE
            if command == 'AT+QENG="neighbourcell"':
                return LTE + '\r\n' + '+QENG: "neighbourcell intra","LTE",1235,322,-80,-12,5,0,0,0,0\r\nOK'
            if command == 'AT+QNWLOCK="common/4g"':
                if lock_4g == 'ERROR':
                    return 'ERROR'
                suffix = ',1234,321' if lock_4g else ''
                return '+QNWLOCK: "common/4g",' + str(lock_4g) + suffix + '\r\nOK'
            if command == 'AT+QNWLOCK="common/5g"':
                if lock_5g == 'ERROR':
                    return 'ERROR'
                suffix = ',627264,886' if lock_5g else ''
                return '+QNWLOCK: "common/5g",' + str(lock_5g) + suffix + '\r\nOK'
            return 'OK'
        client.at_command.side_effect = at_command
        return client

    def test_scan_uses_one_serial_channel_in_order(self):
        client = self.make_client()
        result = cell.scan(client)
        self.assertEqual([call.args[0] for call in client.at_command.call_args_list], [
            'AT+QENG="servingcell"',
            'AT+QENG="neighbourcell"',
            'AT+QNWLOCK="common/4g"',
            'AT+QNWLOCK="common/5g"',
        ])
        self.assertTrue(result['cells'][0]['is_serving'])
        self.assertTrue(result['cells'][1]['rsrp'] >= result['cells'][2]['rsrp'])
        self.assertEqual(result['supported_rats'], ['LTE', 'NR'])
        self.assertFalse(result['verified'])

    def test_active_scan_merges_qscan_and_dedupes_serving(self):
        client = self.make_client()
        original = client.at_command.side_effect
        def at_command(command, timeout=8.0):
            if command == 'AT+QSCAN=3,1':
                self.assertEqual(timeout, 90.0)
                return QSCAN
            return original(command, timeout)
        client.at_command.side_effect = at_command
        result = cell.scan(client, active=True)
        self.assertEqual(client.at_command.call_args_list[-1].args[0], 'AT+QSCAN=3,1')
        identities = {(row['rat'], row['arfcn'], row['pci']) for row in result['cells']}
        self.assertEqual(identities, {('LTE', 1234, 321), ('LTE', 1235, 322), ('NR', 504990, 299)})

    def test_active_scan_rejects_concurrent_request(self):
        client = self.make_client()
        cell._active_scan_lock.acquire()
        try:
            with self.assertRaises(cell.CellAdvancedError) as raised:
                cell.scan(client, active=True)
            self.assertEqual(raised.exception.status, 409)
            client.at_command.assert_not_called()
        finally:
            cell._active_scan_lock.release()

    def test_lock_requires_readback_match(self):
        client = self.make_client(lock_4g=0)
        with self.assertRaises(cell.CellAdvancedError):
            cell.lock(client, 'LTE', 1234, 321)
        self.assertIn('AT+QNWLOCK="common/4g",1,1234,321',
                      [call.args[0] for call in client.at_command.call_args_list])

    def test_lock_success_is_verified(self):
        client = self.make_client(lock_4g=1)
        result = cell.lock(client, 'LTE', 1234, 321)
        self.assertTrue(result['verified'])
        self.assertEqual(result['locks']['LTE']['arfcn'], 1234)
        self.assertEqual(result['locks']['LTE']['pci'], 321)

    def test_nr_lock_uses_pci_arfcn_scs_and_band(self):
        client = self.make_client(lock_5g=1)
        original = client.at_command.side_effect
        def at_command(command, timeout=8.0):
            if command == 'AT+QENG="servingcell"':
                return NR
            return original(command, timeout)
        client.at_command.side_effect = at_command
        result = cell.lock(client, 'NR', 627264, 886)
        self.assertTrue(result['verified'])
        self.assertIn('AT+QNWLOCK="common/5g",886,627264,30,78',
                      [call.args[0] for call in client.at_command.call_args_list])

    def test_lock_readback_does_not_require_servingcell_after_command(self):
        client = self.make_client(lock_5g=1)
        original = client.at_command.side_effect
        commands = []
        def at_command(command, timeout=8.0):
            commands.append(command)
            if command == 'AT+QENG="servingcell"':
                if any('common/5g",299,504990,30,41' in cmd for cmd in commands):
                    return '+QENG: "servingcell","SEARCH"\r\nOK'
                return NR
            if command == 'AT+QNWLOCK="common/5g"':
                return '+QNWLOCK: "common/5g",1,504990,299\r\nOK'
            return original(command, timeout)
        client.at_command.side_effect = at_command
        result = cell.lock(client, 'NR', 504990, 299)
        self.assertTrue(result['verified'])
        set_command = 'AT+QNWLOCK="common/5g",299,504990,30,41'
        set_index = commands.index(set_command)
        self.assertNotIn('AT+QENG="servingcell"', commands[set_index + 1:])

    def test_unlock_requires_readback_clear(self):
        client = self.make_client(lock_5g=1)
        with self.assertRaises(cell.CellAdvancedError):
            cell.unlock(client, 'NR')
        self.assertIn('AT+QNWLOCK="common/5g",0',
                      [call.args[0] for call in client.at_command.call_args_list])

    def test_unlock_succeeds_while_servingcell_is_searching(self):
        client = self.make_client(lock_5g=1)
        original = client.at_command.side_effect
        locked = True
        def at_command(command, timeout=8.0):
            nonlocal locked
            if command == 'AT+QENG="servingcell"':
                return '+QENG: "servingcell","SEARCH"\r\nOK'
            if command == 'AT+QNWLOCK="common/5g",0':
                locked = False
                return 'OK'
            if command == 'AT+QNWLOCK="common/5g"':
                return '+QNWLOCK: "common/5g",1,627264,886\r\nOK' if locked else '+QNWLOCK: "common/5g",0\r\nOK'
            return original(command, timeout)
        client.at_command.side_effect = at_command
        result = cell.unlock(client, 'NR')
        self.assertTrue(result['verified'])
        self.assertIsNone(result['locks']['NR'])

    def test_unlock_success_is_verified(self):
        client = self.make_client(lock_5g=0)
        result = cell.unlock(client, 'NR')
        self.assertTrue(result['verified'])
        self.assertIsNone(result['locks']['NR'])

    def test_timeout_is_not_an_empty_scan(self):
        client = MagicMock()
        client.at_command.return_value = None
        with self.assertRaises(cell.CellAdvancedError):
            cell.scan(client)

    def test_unsupported_lock_query_is_unknown_not_unlocked(self):
        client = self.make_client(lock_4g='ERROR', lock_5g='ERROR')
        result = cell.scan(client)
        self.assertIsNone(result['locks']['LTE'])
        self.assertIsNone(result['locks']['NR'])
        self.assertIn('ERROR', result['lock_errors']['LTE'])
        self.assertIn('ERROR', result['lock_errors']['NR'])

    def test_unlock_error_readback_is_not_verified(self):
        client = self.make_client(lock_5g='ERROR')
        with self.assertRaises(cell.CellAdvancedError):
            cell.unlock(client, 'NR')

    def test_unlock_empty_readback_is_not_verified(self):
        client = self.make_client()
        original = client.at_command.side_effect
        def at_command(command, timeout=8.0):
            if command == 'AT+QNWLOCK="common/5g"':
                return ''
            return original(command, timeout)
        client.at_command.side_effect = at_command
        with self.assertRaises(cell.CellAdvancedError):
            cell.unlock(client, 'NR')

    def test_scan_allows_no_neighbour_cells(self):
        client = self.make_client()
        original = client.at_command.side_effect
        def at_command(command, timeout=8.0):
            if command == 'AT+QENG="neighbourcell"':
                return 'OK'
            return original(command, timeout)
        client.at_command.side_effect = at_command
        result = cell.scan(client)
        self.assertEqual(len(result['cells']), 1)
        self.assertTrue(result['cells'][0]['is_serving'])

    def test_scan_holds_the_serial_transaction(self):
        client = self.make_client()
        client.serial_lock = MagicMock()
        cell.scan(client)
        client.serial_lock.__enter__.assert_called_once_with()
        client.serial_lock.__exit__.assert_called_once()

    def test_invalid_lock_never_sends_at_command(self):
        client = MagicMock()
        with self.assertRaises(cell.CellAdvancedError):
            cell.lock(client, 'LTE', -1, 1)
        client.at_command.assert_not_called()


if __name__ == '__main__':
    unittest.main()

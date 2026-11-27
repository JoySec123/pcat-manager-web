import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))

import cell_advanced as cell


NR = '+QENG: "servingcell","NOCONN","NR5G-SA","TDD",460,00,600C3D001,886,180646,627264,78,12,-95,-11,7,1,25\r\nOK'
LTE = '+QENG: "neighbourcell intra","LTE",1234,321,-91,-12,5,0,0,0,0\r\nOK'
SERVING_LTE = '+QENG: "servingcell","NOCONN","LTE","FDD",460,00,ABC,321,1,1234,3,5,-90,-10,8,0,0\r\nOK'


class CellAdvancedTests(unittest.TestCase):
    def test_serving_nr(self):
        rows = cell.parse_qeng(NR, True)
        self.assertEqual(rows[0], {
            'rat': 'NR', 'band': 'N78', 'arfcn': 627264, 'pci': 886,
            'rsrp': -95, 'rsrq': -11, 'sinr': 7, 'is_serving': True})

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

    def test_validation_precedes_any_command(self):
        for args in [('GSM', 1, 1), ('LTE', True, 1), ('LTE', -1, 1),
                     ('LTE', 65536, 1), ('NR', 3279166, 1), ('LTE', 1, 1008)]:
            with self.assertRaises(cell.CellAdvancedError):
                cell.validate_lock(*args)
        self.assertEqual(cell.validate_lock('nr', '627264', '886'), ('NR', 627264, 886))


if __name__ == '__main__':
    unittest.main()

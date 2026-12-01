import logging
import os
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, 'app'))

for absent in ('fcntl', 'pam', 'serial', 'serial.tools', 'serial.tools.list_ports'):
    if absent not in sys.modules:
        module = types.ModuleType(absent)
        module.__getattr__ = lambda name: types.SimpleNamespace()
        sys.modules[absent] = module

import pcat_util
if 'pcat_util.pcat_logger' not in sys.modules:
    stub = types.ModuleType('pcat_util.pcat_logger')
    stub.logger = logging.getLogger('test_cell_advanced_api')
    sys.modules['pcat_util.pcat_logger'] = stub
    pcat_util.pcat_logger = stub

import cell_advanced
with patch.dict(sys.modules, {'pc_terminal': MagicMock()}), \
        patch.object(pcat_util, 'lxc_manager', MagicMock(), create=True):
    import pcat_manager_web as web


CSRF = 'test-csrf-token'
HEADERS = {'X-CSRF-Token': CSRF}
PAYLOAD = {
    'cells': [],
    'locks': {'LTE': None, 'NR': None},
    'supported_rats': ['LTE', 'NR'],
    'verified': False,
}


class CellAdvancedApiTests(unittest.TestCase):
    def setUp(self):
        web.flask_app.config['TESTING'] = True
        self.client = web.flask_app.test_client()
        with self.client.session_transaction() as session:
            session['username'] = 'admin'
            session['_csrf_token'] = CSRF

    def test_get_returns_scan_once(self):
        with patch.object(cell_advanced, 'scan', return_value=PAYLOAD) as scan:
            response = self.client.get('/api/v1/cell/advanced.json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['status'], 'ok')
        scan.assert_called_once_with(web.pc_app.modem_client)

    def test_manual_scan_uses_the_same_structure(self):
        with patch.object(cell_advanced, 'scan', return_value=PAYLOAD) as scan:
            response = self.client.post('/api/v1/cell/advanced/scan.json', headers=HEADERS)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['status'], 'ok')
        scan.assert_called_once_with(web.pc_app.modem_client, active=True)

    def test_lock_passes_validated_fields_to_the_command_layer(self):
        with patch.object(cell_advanced, 'lock', return_value=PAYLOAD) as lock:
            response = self.client.post('/api/v1/cell/advanced/lock.json',
                                        json={'rat': 'LTE', 'arfcn': 1234, 'pci': 321},
                                        headers=HEADERS)
        self.assertEqual(response.status_code, 200)
        lock.assert_called_once_with(web.pc_app.modem_client, 'LTE', 1234, 321)

    def test_unlock_passes_only_the_rat(self):
        with patch.object(cell_advanced, 'unlock', return_value=PAYLOAD) as unlock:
            response = self.client.post('/api/v1/cell/advanced/unlock.json',
                                        json={'rat': 'NR'}, headers=HEADERS)
        self.assertEqual(response.status_code, 200)
        unlock.assert_called_once_with(web.pc_app.modem_client, 'NR')

    def test_bad_input_maps_to_400(self):
        with patch.object(cell_advanced, 'lock',
                          side_effect=cell_advanced.CellAdvancedError('bad input', 400)):
            response = self.client.post('/api/v1/cell/advanced/lock.json',
                                        json={'rat': 'LTE', 'arfcn': -1, 'pci': 1},
                                        headers=HEADERS)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {'status': 'error', 'message': 'bad input'})

    def test_modem_error_maps_to_502(self):
        with patch.object(cell_advanced, 'scan',
                          side_effect=cell_advanced.CellAdvancedError('serial timeout')):
            response = self.client.post('/api/v1/cell/advanced/scan.json', headers=HEADERS)
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.get_json()['message'], 'serial timeout')

    def test_modifying_requests_require_csrf(self):
        with patch.object(cell_advanced, 'lock') as lock:
            response = self.client.post('/api/v1/cell/advanced/lock.json',
                                        json={'rat': 'LTE', 'arfcn': 1234, 'pci': 321})
        self.assertEqual(response.status_code, 400)
        lock.assert_not_called()

    def test_routes_are_marked_for_the_auth_audit(self):
        for name in ('cell_advanced_lock_api', 'cell_advanced_unlock_api'):
            self.assertTrue(getattr(web, name)._pcat_auth_wrapped)


class SmsApiTests(unittest.TestCase):
    def setUp(self):
        web.flask_app.config['TESTING'] = True
        self.client = web.flask_app.test_client()
        with self.client.session_transaction() as session:
            session['username'] = 'admin'
            session['_csrf_token'] = CSRF

    def test_failed_sms_returns_the_modem_error(self):
        web.pc_app.sms_client = MagicMock()
        web.pc_app.sms_client.last_error = "Modem did not send '>' prompt for PDU input"
        with patch.object(web.pc_app.sms_client, 'send_sms', return_value=False):
            response = self.client.post('/api/v2/modem/sms/send.json',
                                        json={'send_to': '10086', 'msg': '流量'},
                                        headers=HEADERS)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['status'], 'failed')
        self.assertIn("did not send '>' prompt", response.get_json()['message'])


if __name__ == '__main__':
    unittest.main()

import os
import shutil
import subprocess
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.modules['fcntl'] = types.ModuleType('fcntl')
sys.modules['pc_terminal'] = MagicMock()
sys.modules['pcat_util.lxc_manager'] = MagicMock()


class CellAdvancedTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.modem = Path(root, 'app/templates/modem.html').read_text(encoding='utf-8')
        cls.panel = Path(root, 'app/templates/_cell_advanced.html').read_text(encoding='utf-8')

    def test_advanced_tab_exists(self):
        self.assertIn("switch_tab('cell_advanced')", self.modem)
        self.assertIn('cell_advanced', self.modem)
        self.assertIn('x-show="tab_page === \'cell_advanced\'"', self.panel)

    def test_panel_uses_all_four_endpoints_without_polling(self):
        self.assertIn('/api/v1/cell/advanced.json', self.panel)
        self.assertIn('/api/v1/cell/advanced/scan.json', self.panel)
        self.assertIn('/api/v1/cell/advanced/lock.json', self.panel)
        self.assertIn('/api/v1/cell/advanced/unlock.json', self.panel)
        self.assertNotIn('setInterval', self.panel)

    def test_table_contains_signal_and_identity_fields(self):
        for field in ('cell.rat', 'cell.band', 'cell.arfcn', 'cell.pci',
                      'cell.rsrp', 'cell.rsrq', 'cell.sinr', 'cell.is_serving'):
            self.assertIn(field, self.panel)

    def test_actions_require_confirmation_and_disable_while_busy(self):
        self.assertIn('confirmLock', self.panel)
        self.assertIn('confirmUnlock', self.panel)
        self.assertIn('cell_advanced_disconnect_warning', self.panel)
        self.assertIn(':disabled="action', self.panel)
        self.assertIn('response.ok', self.panel)
        self.assertIn('executeConfirm', self.panel)

    def test_fetch_returns_a_promise(self):
        self.assertIn("return fetch(path, Object.assign({}, options, { headers }))", self.panel)
        self.assertNotIn("return fetch(path, Object.assign({}, options, { headers })", self.panel.replace(
            "return fetch(path, Object.assign({}, options, { headers }))", ""))

    @unittest.skipUnless(shutil.which('node'), 'node is required for JavaScript syntax validation')
    def test_javascript_syntax(self):
        script = self.panel.split('<script>', 1)[1].split('</script>', 1)[0]
        result = subprocess.run(['node', '--check'], input=script, text=True,
                                capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_empty_lock_does_not_dereference_null(self):
        self.assertIn('<template x-if="locks[rat]">', self.panel)
        self.assertNotIn('<span x-show="locks[rat]" class="text-gray-700">', self.panel)

    def test_actions_are_disabled_during_scan_and_stale_responses_are_ignored(self):
        self.assertGreaterEqual(self.panel.count(':disabled="loading || action !=='), 3)
        self.assertIn('request_id', self.panel)
        self.assertIn('requestId === this.request_id', self.panel)

    def test_unknown_lock_state_is_not_shown_as_unlocked(self):
        self.assertIn('lock_errors', self.panel)
        self.assertIn('cell_lock_unknown', self.panel)
        self.assertIn('!locks[rat] && !lock_errors[rat]', self.panel)

    def test_successful_sms_blocks_duplicates_until_the_success_timer_finishes(self):
        start = self.modem.index('      send_sms() {')
        end = self.modem.index('      save_modem_config() {', start)
        send = self.modem[start:end]
        self.assertNotIn('.finally(() =>', send)
        timeout = send.index('setTimeout(() =>')
        self.assertIn('this.sending_sms = false', send[timeout:timeout + 700])
        self.assertIn('.catch((error) =>', send)
        self.assertIn('this.sending_sms = false', send[send.index('.catch((error) =>'):])

    def test_create_table_uses_the_existing_button_style(self):
        self.assertIn('createHookHistoryTable()', self.modem)
        self.assertNotIn('bg-purple-600', self.modem)
        self.assertIn('bg-pcatblue', self.modem)

    def test_send_sms_has_pending_state_and_error_handling(self):
        modal = Path(__file__).resolve().parents[1].joinpath('app/templates/_send_message_modal.html').read_text(encoding='utf-8')
        self.assertIn('sending_sms', self.modem)
        self.assertIn('response.ok', self.modem)
        self.assertIn('.catch', self.modem)
        self.assertIn(':disabled="sending_sms"', modal)


if __name__ == '__main__':
    unittest.main()

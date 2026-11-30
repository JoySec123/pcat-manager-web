#!/usr/bin/env python3

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PRESETS = ROOT / 'app/static/advanced-themes'


class AdvancedThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = (ROOT / 'app/templates/screen.html').read_text(encoding='utf-8')

    def test_advanced_theme_area_is_separate_from_color_themes(self):
        self.assertIn('advancedThemes', self.template)
        self.assertIn('applyAdvancedTheme', self.template)
        self.assertIn('advanced_theme_backup', self.template)
        self.assertIn('restoreAdvancedBackup', self.template)

    def test_apply_imports_layout_and_live_data_sources(self):
        self.assertIn('usr.display_template = preset.display_template', self.template)
        self.assertIn('usr.custom_metrics = preset.custom_metrics', self.template)
        self.assertIn('advanced-themes/', self.template)

    def test_builtin_packages_have_complete_layouts(self):
        expected = {
            'claude_light', 'claude_dark', 'codex_light', 'codex_dark',
            'matrix', 'acid', 'hud', 'synthwave', 'neon', 'pcat_slate',
        }
        self.assertEqual({p.stem for p in PRESETS.glob('*.json')}, expected)
        for path in PRESETS.glob('*.json'):
            with self.subTest(preset=path.stem):
                cfg = json.loads(path.read_text(encoding='utf-8'))
                elements = cfg['display_template']['elements']
                self.assertGreaterEqual(len(elements), 5)
                self.assertIn('custom_metrics', cfg)

    def test_ping_interval_is_editable_and_saved(self):
        self.assertIn('basic.ping_interval_seconds', self.template)
        self.assertIn('ping_interval_seconds:', self.template)
        self.assertIn('min="1" max="3600"', self.template)

    def test_screen_and_modem_pages_share_modern_card_styling(self):
        self.assertIn('screen-page', self.template)
        styles = (ROOT / 'app/static/pcat-modern.css').read_text(encoding='utf-8')
        self.assertIn('.screen-page .grow', styles)
        self.assertIn('.modem-page .modem-tabs', styles)

    def test_nested_info_tables_do_not_add_opaque_white_layers(self):
        styles = (ROOT / 'app/static/pcat-modern.css').read_text(encoding='utf-8')
        block = styles.split('.modem-page .list-info,', 1)[1].split('}', 1)[0]
        self.assertIn('.screen-page .list-info', block)
        self.assertIn('background: transparent', block)
        self.assertIn('box-shadow: none', block)

    def test_user_can_upload_export_and_delete_packages(self):
        self.assertIn('uploadThemePackage', self.template)
        self.assertIn('deleteUserTheme', self.template)
        self.assertIn('type="file"', self.template)
        self.assertIn('?download=1', self.template)
        self.assertIn('advancedThemes.concat(userThemes)', self.template)

    def test_location_sources_use_reachable_ipinfo_with_slow_refresh(self):
        for path in PRESETS.glob('*.json'):
            with self.subTest(preset=path.stem):
                sources = json.loads(path.read_text(encoding='utf-8'))['custom_metrics']['sources']
                self.assertTrue(sources)
                for source in sources:
                    self.assertEqual(source['config']['url'], 'https://ipinfo.io/json')
                    self.assertEqual(source['config']['interval'], 900)

    def test_network_preset_contains_real_ip_and_traffic_fields(self):
        cfg = json.loads((PRESETS / 'matrix.json').read_text(encoding='utf-8'))
        elements = cfg['display_template']['elements']
        keys = {el.get('data_key') for page in elements.values() for el in page}
        self.assertIn('PUBLIC_IP', keys)
        self.assertIn('WanDOWN', keys)
        self.assertIn('WanUP', keys)


if __name__ == '__main__':
    unittest.main()

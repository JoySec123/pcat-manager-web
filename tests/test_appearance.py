#!/usr/bin/env python3

import os
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))


class AppearanceTests(unittest.TestCase):
    def setUp(self):
        self.module_patch = patch.dict('sys.modules', {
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
        self.module_patch.start()
        import pcat_manager_web
        self.module = pcat_manager_web
        self.store = {}
        self.module.pcat_config.get_user_config_key.side_effect = \
            lambda key, fallback=None: self.store.get(key, fallback)
        self.module.pcat_config.set_user_config_key.side_effect = \
            lambda key, value: self.store.__setitem__(key, value)

    def tearDown(self):
        self.module_patch.stop()

    def test_named_themes_persist(self):
        for name in ('light', 'dark', 'claude', 'codex', 'ios26'):
            self.assertTrue(self.module.set_explicit_theme(name))
            self.assertEqual(self.module.explicit_theme(), name)

    def test_auto_clears_explicit_theme(self):
        self.module.set_explicit_theme('claude')
        self.assertTrue(self.module.set_explicit_theme('auto'))
        self.assertIsNone(self.module.explicit_theme())

    def test_unknown_theme_is_rejected(self):
        self.assertFalse(self.module.set_explicit_theme('blue'))


class AppearanceTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.template = (root / 'app/templates/_base.html').read_text(encoding='utf-8')
        cls.styles = (root / 'app/static/pcat-modern.css').read_text(encoding='utf-8')
        cls.notification = (root / 'app/templates/_notification.html').read_text(encoding='utf-8')
        cls.modem = (root / 'app/templates/modem.html').read_text(encoding='utf-8')
        cls.login = (root / 'app/templates/login.html').read_text(encoding='utf-8')
        cls.theme_js = (root / 'app/static/theme.js').read_text(encoding='utf-8')

    def test_system_modals_are_outside_the_header_stacking_context(self):
        header_end = self.template.index('<!-- /end nav header -->')
        modal = self.template.index('{% include "_reboot_confirm_modal.html" %}')
        self.assertGreater(modal, header_end)

    def test_appearance_menu_has_a_responsive_width_without_horizontal_scrolling(self):
        self.assertIn('class="user-menu"', self.template)
        self.assertIn('width: min(22rem, calc(100vw - 1rem))', self.styles)
        self.assertIn('overflow-x: hidden', self.styles)
        self.assertIn('--pcat-menu-bg', self.styles)
        self.assertIn('background: var(--pcat-menu-bg)', self.styles)

    def test_toasts_are_centered_and_never_render_empty(self):
        self.assertIn('app-toast', self.notification)
        self.assertIn('role="status"', self.notification)
        self.assertIn('notification.show &&', self.notification)
        self.assertIn('app-toast', self.template)
        self.assertIn('left: 50%', self.styles)
        self.assertIn('top: 50%', self.styles)
        self.assertIn('translate(-50%, -50%)', self.styles)

    def test_background_state_is_valid_javascript_and_has_visible_opacity(self):
        self.assertIn('window.PCAT_BACKGROUND = { image: {{ background_url|tojson }}, opacity: {{ background_opacity|tojson }}, component_opacity: {{ component_opacity|tojson }} };', self.template)
        self.assertIn('x-model="background_opacity"', self.template)
        self.assertIn("background_opacity + '%'", self.template)
        self.assertIn('component_opacity: {{component_opacity}}', self.template)
        self.assertIn('x-model="component_opacity"', self.template)
        self.assertIn('setComponentOpacity', self.template)
        self.assertIn('--pcat-surface-alpha', self.theme_js)

    def test_custom_background_extends_behind_the_header(self):
        self.assertIn('has-custom-background', self.theme_js)
        self.assertIn('has-custom-background', self.styles)
        self.assertIn('--pcat-header-bg', self.styles)
        self.assertIn('backdrop-filter: blur(16px)', self.styles)

    def test_login_background_state_is_valid_javascript(self):
        self.assertIn('window.PCAT_BACKGROUND = { image: {{ background_url|tojson }}, opacity: {{ background_opacity|tojson }}, component_opacity: {{ component_opacity|tojson }} };', self.login)
        self.assertNotIn('opacity: {{ background_opacity|tojson }};', self.login)

    def test_login_logo_preserves_its_natural_aspect_ratio(self):
        self.assertIn('.login-card .login-brand img {', self.styles)
        logo_rule = self.styles.split('.login-card .login-brand img {', 1)[1].split('}', 1)[0]
        self.assertIn('width: 112px', logo_rule)
        self.assertIn('height: auto', logo_rule)
        self.assertIn('max-height: none', logo_rule)
        self.assertIn('object-fit: contain', logo_rule)
        self.assertIn('/static/pcat-modern.css?v={{ cache_bust_version }}', self.login)

    def test_custom_background_keeps_secondary_text_readable(self):
        self.assertIn('--pcat-contrast-muted: #334155', self.styles)
        self.assertIn('html.dark {', self.styles)
        self.assertIn('--pcat-contrast-muted: #cbd5e1', self.styles)
        self.assertIn('.has-custom-background body .text-gray-400', self.styles)
        self.assertIn('.has-custom-background body .text-gray-500', self.styles)
        self.assertIn('color: var(--pcat-contrast-muted) !important', self.styles)

    def test_modem_tabs_scroll_and_values_wrap(self):
        self.assertIn('modem-tabs', self.modem)
        self.assertIn('modem-page', self.modem)
        self.assertIn('.modem-tabs', self.styles)
        self.assertIn('overflow-x: auto', self.styles)
        self.assertIn('.modem-page .list-info td', self.styles)

    def test_modem_tabs_shrink_inside_the_mobile_card(self):
        self.assertIn('.modem-page .grow > .border-b:first-child > h5 {', self.styles)
        header_rule = self.styles.split('.modem-page .grow > .border-b:first-child > h5 {', 1)[1].split('}', 1)[0]
        tabs_rule = self.styles.split('.modem-page .modem-tabs {', 1)[1].split('}', 1)[0]
        self.assertIn('min-width: 0', header_rule)
        self.assertIn('min-width: 0', tabs_rule)

    def test_official_update_is_hidden_on_photonicat2(self):
        self.assertEqual(self.template.count('{% if not is_photonicat2 %}'), 2)
        self.assertIn('def update_action():\n    if is_photonicat2:\n        return redirect("/")', (Path(__file__).resolve().parents[1] / 'app/pcat_manager_web.py').read_text(encoding='utf-8'))

    def test_all_secondary_tabs_share_one_modern_style(self):
        self.assertIn('.page-tabs {', self.styles)
        self.assertIn('.page-tabs .text-pcatblue', self.styles)
        for name in ('device_control.html', 'modem.html', 'screen.html', 'nas.html', 'lxc.html', 'terminal.html', 'general_settings.html', 'timer.html', 'settings.html'):
            content = (Path(__file__).resolve().parents[1] / 'app/templates' / name).read_text(encoding='utf-8')
            self.assertIn('page-tabs', content, name)

    def test_settings_tabs_fill_the_row_and_highlight_the_active_link(self):
        self.assertIn('.page-tabs > ul {', self.styles)
        self.assertIn('.page-tabs > ul > li {', self.styles)
        self.assertIn('.page-tabs li.border-b-2 > a {', self.styles)
        list_rule = self.styles.split('.page-tabs > ul {', 1)[1].split('}', 1)[0]
        item_rule = self.styles.split('.page-tabs > ul > li {', 1)[1].split('}', 1)[0]
        active_link_rule = self.styles.split('.page-tabs li.border-b-2 > a {', 1)[1].split('}', 1)[0]
        self.assertIn('width: 100%', list_rule)
        self.assertIn('flex: 1 1 0', item_rule)
        self.assertIn('color: var(--pcat-accent) !important', active_link_rule)

    def test_selected_tabs_have_a_non_color_indicator(self):
        self.assertIn('.page-tabs li.border-b-2::after', self.styles)
        self.assertIn('.page-tabs button.border-b-2::after', self.styles)
        self.assertIn('.page-tabs .text-pcatblue::after', self.styles)
        self.assertIn('border-bottom: 2px solid var(--pcat-accent)', self.styles)

    def test_duplicate_page_headings_are_hidden(self):
        self.assertIn('#page-content > div > div:first-child > h1', self.styles)
        self.assertIn('display: none', self.styles)

    def test_page_clearance_tracks_the_actual_header_height(self):
        self.assertIn('id="page-content"', self.template)
        self.assertIn('ResizeObserver', self.template)
        self.assertIn('--pcat-header-height', self.template)
        self.assertIn('.has-site-header > div', self.styles)
        self.assertIn('.has-site-header .md\\:pt-28', self.styles)

    def test_accent_borders_do_not_override_selected_button_text(self):
        text_rule = self.styles.split('.text-pcatblue {', 1)[1].split('}', 1)[0]
        self.assertNotIn('.border-pcatblue', text_rule)
        self.assertNotIn('.border-b-pcatblue', text_rule)

    def test_desktop_navigation_is_integrated_with_the_header(self):
        nav = self.styles.split('#nav-content {', 1)[1].split('}', 1)[0]
        links = self.styles.split('#nav-content ul {', 1)[1].split('}', 1)[0]
        self.assertIn('box-shadow: none', nav)
        self.assertIn('background: transparent', links)

    def test_header_status_uses_unified_buttons_and_egress_dots(self):
        self.assertIn('class="header-status ', self.template)
        self.assertIn('class="advanced-admin-link"', self.template)
        self.assertIn('class="battery-status ', self.template)
        self.assertIn('class="user-menu-button"', self.template)
        self.assertIn('class="status-egress"', self.template)
        self.assertNotIn('linear-gradient(to bottom, #4ADE80', self.template)
        self.assertIn('.header-status {', self.styles)
        self.assertIn('#network-status > div {', self.styles)
        self.assertIn('.status-egress {', self.styles)
        self.assertIn('.user-menu-button {', self.styles)

    def test_header_status_compacts_on_narrow_screens(self):
        self.assertIn('class="advanced-admin-label"', self.template)
        self.assertIn('.advanced-admin-label {', self.styles)
        self.assertIn('display: none', self.styles)
        self.assertIn('.battery-status svg {', self.styles)

    def test_tab_panels_opt_into_lightweight_motion(self):
        self.assertIn('@media (prefers-reduced-motion: no-preference)', self.styles)
        self.assertIn('@view-transition', self.styles)
        self.assertIn('navigation: auto', self.styles)
        self.assertIn('@keyframes pcat-tab-panel-in', self.styles)
        self.assertIn('animation: pcat-tab-panel-in 150ms ease-out both', self.styles)
        self.assertIn('transform: translateY(4px)', self.styles)
        for name in ('device_control.html', 'modem.html', 'screen.html', 'nas.html', 'lxc.html'):
            content = (Path(__file__).resolve().parents[1] / 'app/templates' / name).read_text(encoding='utf-8')
            self.assertIn('pcat-tab-panel', content, name)

    def test_cross_page_transition_keeps_the_header_stable(self):
        self.assertIn('view-transition-name: site-header', self.styles)
        self.assertIn('::view-transition-old(site-header)', self.styles)
        self.assertIn('::view-transition-new(site-header)', self.styles)
        self.assertIn('@keyframes pcat-view-in', self.styles)
        self.assertIn('@keyframes pcat-view-out', self.styles)

    def test_footer_clock_ticks_every_second_and_is_legible(self):
        self.assertIn('class="footer-clock"', self.template)
        self.assertIn('x-text="$store.app.footer_datetime()"', self.template)
        self.assertIn('set_footer_time(data.date, data.time)', self.template)
        self.assertIn('this.update_footer_clock();', self.template)
        self.assertIn('footer_now: 0', self.template)
        self.assertIn('.footer-clock {', self.styles)
        self.assertIn('font-weight: 600', self.styles)
        self.assertIn('font-variant-numeric: tabular-nums', self.styles)

    def test_user_menu_prioritizes_appearance_and_places_actions_last(self):
        appearance = self.template.index('<div class="appearance-panel">')
        locale = self.template.index('href="/switch_locale"')
        reboot = self.template.index("reboot_reason = ''; reboot_dlg_open = true")
        poweroff = self.template.index('poweroff_dlg_open = true; user_menu_open = false')
        logout = self.template.index('href="/logout"')
        self.assertLess(appearance, locale)
        self.assertLess(locale, reboot)
        self.assertLess(reboot, poweroff)
        self.assertLess(poweroff, logout)


class DashboardTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.template = (root / 'app/templates/index.html').read_text(encoding='utf-8')
        cls.styles = (root / 'app/static/pcat-modern.css').read_text(encoding='utf-8')

    def test_dashboard_uses_responsive_cards_and_rows(self):
        self.assertIn('dashboard-grid', self.template)
        self.assertEqual(self.template.count('dashboard-card'), 4)
        self.assertIn('.dashboard-card tr', self.styles)
        self.assertIn('overflow-wrap: anywhere', self.styles)

    def test_dashboard_values_stack_on_narrow_screens(self):
        self.assertIn('@media (max-width: 640px)', self.styles)
        self.assertIn('.dashboard-card td', self.styles)
        self.assertIn('grid-template-columns: minmax(0, 1fr)', self.styles)

    def test_dashboard_exposes_real_battery_health_with_an_unknown_state(self):
        self.assertIn('locales["dashboard_battery_health"]', self.template)
        self.assertIn("health_pct !== null ? health_pct + '%' : '--'", self.template)
        self.assertIn('this.health_pct = data.health_pct', self.template)


if __name__ == '__main__':
    unittest.main()

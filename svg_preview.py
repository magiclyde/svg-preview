"""SVG preview plugin for Sublime Text.

Commands:
    svg_preview             manual preview popup
    svg_preview_toggle_auto toggle auto-refresh for the current view

Auto preview: on load (if enabled), on save, and while typing
(debounced, only when the popup is already visible).
"""

import os
import threading
from pathlib import Path

import sublime
import sublime_plugin

from . import core

SETTINGS_FILE = 'svg_preview.sublime-settings'
STATUS_KEY = 'svg_preview'
_timers = {}  # view.id() -> threading.Timer


def setting(view, key, default=None):
    """Per-view override first, then global settings."""
    value = view.settings().get('svg_preview_' + key)
    if value is not None:
        return value
    return sublime.load_settings(SETTINGS_FILE).get(key, default)


def is_svg(view):
    name = view.file_name()
    if name and name.lower().endswith('.svg'):
        return True
    # Unsaved buffer: allow when XML/SVG syntax is selected.
    if name is None:
        return view.match_selector(0, 'text.xml')
    return False


def _html(png, background):
    style = ' style="background-color:{}"'.format(background) if background else ''
    return '<div{}><img src="{}"></div>'.format(style, Path(png).as_uri())


def _show(view, png):
    try:
        w, h = view.viewport_extent()
        view.show_popup(_html(png, setting(view, 'popup_background', '')),
                        flags=sublime.COOPERATE_WITH_AUTO_COMPLETE,
                        max_width=max(200, int(w * 0.9)),
                        max_height=max(200, int(h * 0.9)))
    except Exception as e:  # view may have been closed meanwhile
        print('SVG Preview: 弹窗失败: {}'.format(e))


def _error(view, exc):
    print('SVG Preview:', exc)
    try:
        sublime.error_message('SVG Preview: {}'.format(exc))
    except Exception:
        pass


def preview(view):
    """Convert current buffer content and show it in a popup."""
    if not is_svg(view):
        return
    content = view.substr(sublime.Region(0, view.size())).encode('utf-8')
    converter = setting(view, 'converter', 'rsvg-convert')
    try:
        zoom = float(setting(view, 'zoom', 1.0))
    except (TypeError, ValueError):
        zoom = 1.0
    cache_dir = os.path.join(sublime.cache_path(), 'svg_preview')

    def work():
        try:
            png = core.convert(content, converter, zoom, cache_dir=cache_dir)
        except (core.ConverterNotFoundError, core.ConversionError) as e:
            sublime.set_timeout(lambda: _error(view, e))
            return
        sublime.set_timeout(lambda: _show(view, png))

    sublime.set_timeout_async(work, 0)


def _debounced_preview(view, delay):
    vid = view.id()
    timer = _timers.pop(vid, None)
    if timer:
        timer.cancel()

    def fire():
        _timers.pop(vid, None)
        sublime.set_timeout(lambda: _refresh_if_popup_open(view))

    timer = threading.Timer(delay, fire)
    _timers[vid] = timer
    timer.start()


def _refresh_if_popup_open(view):
    try:
        if view.window() is not None and view.is_popup_visible():
            preview(view)
    except Exception:
        pass


def _update_status(view):
    if setting(view, 'auto_preview', True):
        view.set_status(STATUS_KEY, 'SVG 自动预览')
    else:
        view.set_status(STATUS_KEY, 'SVG 预览: 手动')


class SvgPreviewCommand(sublime_plugin.TextCommand):
    def run(self, edit):
        preview(self.view)

    def is_enabled(self):
        return is_svg(self.view)


class SvgPreviewToggleAutoCommand(sublime_plugin.TextCommand):
    def run(self, edit):
        view = self.view
        auto = not setting(view, 'auto_preview', True)
        view.settings().set('svg_preview_auto_preview', auto)
        _update_status(view)
        if auto:
            preview(view)
        else:
            view.hide_popup()


class SvgPreviewListener(sublime_plugin.EventListener):
    def on_load_async(self, view):
        if is_svg(view):
            _update_status(view)
            if setting(view, 'auto_preview', True):
                sublime.set_timeout(lambda: preview(view), 150)

    def on_post_save_async(self, view):
        vid = view.id()
        timer = _timers.pop(vid, None)
        if timer:
            timer.cancel()
        if is_svg(view) and setting(view, 'auto_preview', True) \
                and setting(view, 'refresh_on_save', True):
            preview(view)

    def on_modified_async(self, view):
        if not is_svg(view) or not setting(view, 'auto_preview', True) \
                or not setting(view, 'refresh_on_modified', True):
            return
        try:
            delay = float(setting(view, 'modified_debounce', 0.8))
        except (TypeError, ValueError):
            delay = 0.8
        _debounced_preview(view, delay)

    def on_close(self, view):
        timer = _timers.pop(view.id(), None)
        if timer:
            timer.cancel()

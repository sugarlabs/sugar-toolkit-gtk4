"""
Tests for Window (GTK4)
"""

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest

from sugar4.graphics.window import Window


@pytest.fixture
def gtk_app():
    app = Gtk.Application()
    yield app
    app.quit()


def test_window_creation(gtk_app):
    """Test that a Window can be created and basic properties work."""
    win = Window(application=gtk_app)
    assert isinstance(win, Window)
    assert win.get_enable_fullscreen_mode() is True
    assert win.is_fullscreen() is False


def _find_overlay(widget):
    """Find the Gtk.Overlay within a widget subtree using public GTK4 APIs."""
    if widget is None:
        return None
    if isinstance(widget, Gtk.Overlay):
        return widget
    child = widget.get_first_child()
    while child is not None:
        found = _find_overlay(child)
        if found is not None:
            return found
        child = child.get_next_sibling()
    return None


def _spy_remove_overlay(monkeypatch):
    """Record calls to Gtk.Overlay.remove_overlay while preserving behaviour."""
    calls = []
    original = Gtk.Overlay.remove_overlay

    def wrapper(self, widget):
        calls.append((self, widget))
        return original(self, widget)

    monkeypatch.setattr(Gtk.Overlay, "remove_overlay", wrapper)
    return calls


def test_window_canvas_set_get(gtk_app):
    """Test setting and getting the canvas widget."""
    win = Window(application=gtk_app)
    canvas = Gtk.Label(label="Canvas Widget")
    win.set_canvas(canvas)
    assert win.get_canvas() is canvas
    # Property access
    win.canvas = canvas
    assert win.canvas is canvas


def test_window_canvas_lifecycle(gtk_app, monkeypatch):
    """Test initial assignment, same-widget reassignment, replacement, and removal."""
    remove_overlay_calls = _spy_remove_overlay(monkeypatch)
    win = Window(application=gtk_app)
    overlay = _find_overlay(win.get_child())
    assert overlay is not None
    assert overlay.get_child() is None

    first = Gtk.Label(label="First Canvas")
    second = Gtk.Label(label="Second Canvas")

    # Initial assignment
    win.set_canvas(first)
    assert win.get_canvas() is first
    assert overlay.get_child() is first
    assert first.get_parent() is overlay
    assert first.get_hexpand() is True
    assert first.get_vexpand() is True

    # Reassigning the same canvas should be a no-op
    parent_changes = []
    handler_id = first.connect(
        "notify::parent", lambda *args: parent_changes.append(args)
    )
    try:
        win.set_canvas(first)
    finally:
        first.disconnect(handler_id)
    assert parent_changes == []
    assert win.get_canvas() is first
    assert overlay.get_child() is first
    assert first.get_parent() is overlay

    # Replacing with a different canvas unparents the old one
    win.set_canvas(second)
    assert win.get_canvas() is second
    assert overlay.get_child() is second
    assert second.get_parent() is overlay
    assert first.get_parent() is None
    assert second.get_hexpand() is True
    assert second.get_vexpand() is True

    # Removing the canvas with None clears the overlay main child
    win.set_canvas(None)
    assert win.get_canvas() is None
    assert overlay.get_child() is None
    assert second.get_parent() is None

    # Main child transitions must never call Gtk.Overlay.remove_overlay()
    assert remove_overlay_calls == []


def test_window_canvas_replace_preserves_alert_overlay(gtk_app, monkeypatch):
    """Test that replacing or removing the canvas keeps alert overlays attached."""
    remove_overlay_calls = _spy_remove_overlay(monkeypatch)
    win = Window(application=gtk_app)
    overlay = _find_overlay(win.get_child())
    assert overlay is not None

    alert = Gtk.Label(label="Alert")
    win.add_alert(alert)
    assert alert.get_parent() is overlay
    assert overlay.get_child() is None

    first = Gtk.Label(label="First Canvas")
    second = Gtk.Label(label="Second Canvas")

    win.set_canvas(first)
    win.set_canvas(second)
    assert overlay.get_child() is second
    assert first.get_parent() is None
    assert alert.get_parent() is overlay

    win.set_canvas(None)
    assert overlay.get_child() is None
    assert second.get_parent() is None
    assert alert.get_parent() is overlay

    assert remove_overlay_calls == []


def test_window_toolbar_set_get(gtk_app):
    """Test setting and getting the toolbar box."""
    win = Window(application=gtk_app)
    toolbar = Gtk.Box()
    win.set_toolbar_box(toolbar)
    assert win.get_toolbar_box() is toolbar
    # Property access
    win.toolbar_box = toolbar
    assert win.toolbar_box is toolbar


def test_window_fullscreen_toggle(gtk_app):
    """Test fullscreen and unfullscreen logic."""
    win = Window(application=gtk_app)
    win.fullscreen()
    assert win.is_fullscreen() is True
    win.unfullscreen()
    assert win.is_fullscreen() is False


def test_window_alert_add_remove(gtk_app):
    """Test adding and removing alerts."""
    win = Window(application=gtk_app)
    alert = Gtk.Label(label="Alert")
    win.add_alert(alert)
    assert alert in win._alerts
    win.remove_alert(alert)
    assert alert not in win._alerts


def test_window_enable_fullscreen_mode_property(gtk_app):
    """Test enable_fullscreen_mode property getter/setter."""
    win = Window(application=gtk_app)
    win.set_enable_fullscreen_mode(False)
    assert win.get_enable_fullscreen_mode() is False
    win.set_enable_fullscreen_mode(True)
    assert win.get_enable_fullscreen_mode() is True

"""Tests for SpeechManager."""

import os
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

try:
    import gi

    gi.require_version("Gdk", "4.0")
    from gi.repository import Gdk

    GTK_AVAILABLE = True
except (ImportError, ValueError):
    GTK_AVAILABLE = False

if GTK_AVAILABLE:
    from sugar4.speech import SpeechManager


@unittest.skipUnless(GTK_AVAILABLE, "GTK4 not available")
class TestSaySelectedText(unittest.TestCase):
    def test_reads_primary_clipboard_and_speaks_it(self):
        manager = SpeechManager()
        clipboard = Mock()
        clipboard.read_text_finish.return_value = "hello"
        display = Mock()
        display.get_primary_clipboard.return_value = clipboard

        with patch.object(Gdk.Display, "get_default", return_value=display):
            manager.say_selected_text()

        clipboard.read_text_async.assert_called_once()
        cancellable, callback, user_data = clipboard.read_text_async.call_args[0]
        self.assertIsNone(cancellable)
        self.assertIsNone(user_data)

        with patch.object(manager, "say_text") as say_text:
            callback(clipboard, "result", user_data)
        clipboard.read_text_finish.assert_called_once_with("result")
        say_text.assert_called_once_with("hello")


if __name__ == "__main__":
    unittest.main()

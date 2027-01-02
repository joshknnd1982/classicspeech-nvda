"""A window of a program of its own, which Linda knows as letters: an edit field, which has the focus, and a button with a long name."""

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

window = Gtk.Window(title="My letters")
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
entry = Gtk.Entry()
box.add(Gtk.Label(label="File name:", mnemonic_widget=entry))
box.add(entry)
box.add(Gtk.Button(label="Ask me again before another letter is saved in the same folder under this name"))
window.add(box)
window.connect("destroy", Gtk.main_quit)
window.show_all()
entry.grab_focus()
Gtk.main()

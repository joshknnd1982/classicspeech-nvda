"""Stands in for Microsoft Edge: a GTK 3 window that shows alerts, as a Chromium browser does for its notifications.

Each line on its standard input is the words of one. A line that begins with "say " is announced without an object for it, in
the other way a program has.
"""

import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Atk", "1.0")
from gi.repository import Atk, Gio, GLib, Gtk  # noqa: E402

window = Gtk.Window(title="Edge stand-in")
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
button = Gtk.Button(label="New tab")
box.add(button)
window.add(box)
window.connect("destroy", Gtk.main_quit)
window.show_all()


def heard(stream, result):
	line, _length = stream.read_line_finish_utf8(result)
	if line is None:
		Gtk.main_quit()
		return
	if line.startswith("say "):
		window.get_accessible().emit("announcement", line[4:])
	else:
		label = Gtk.Label(label=line)
		label.get_accessible().set_role(Atk.Role.ALERT)
		label.get_accessible().set_name(line)
		box.add(label)
		label.show()
	stream.read_line_async(GLib.PRIORITY_DEFAULT, None, heard)


words = Gio.DataInputStream.new(Gio.UnixInputStream.new(0, False))
words.read_line_async(GLib.PRIORITY_DEFAULT, None, heard)
print("ready", flush=True)
sys.stdout.flush()
Gtk.main()

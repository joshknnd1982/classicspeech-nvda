"""Dialogs of the toolkits Linux programs are made with, for NVDA+E.

	python3 dialogs.py gtk3|gtk4|gtk4bar|qt

The dialog has an edit field, which has the focus, and the buttons Help, Cancel and Save. Save is the default.
With gtk4bar the dialog draws its own title bar and shadow, as the programs of GNOME do.
"""

import os
import sys

TITLE = "Save the letter"


def gtk3():
	import gi

	gi.require_version("Gtk", "3.0")
	from gi.repository import Gtk

	dialog = Gtk.Dialog(title=TITLE)
	dialog.add_button("Help", 1)
	dialog.add_button("Cancel", 2)
	dialog.add_button("Save", 3)
	dialog.set_default_response(3)
	entry = Gtk.Entry(activates_default=True)
	label = Gtk.Label(label="File name:", mnemonic_widget=entry)
	dialog.get_content_area().add(label)
	dialog.get_content_area().add(entry)
	dialog.connect("response", Gtk.main_quit)
	dialog.show_all()
	entry.grab_focus()
	Gtk.main()


def gtk4():
	import gi

	gi.require_version("Gtk", "4.0")
	from gi.repository import GLib, Gtk

	Gtk.init()
	dialog = Gtk.Dialog(title=TITLE)
	entry = Gtk.Entry(activates_default=True)
	label = Gtk.Label(label="File name:", mnemonic_widget=entry)
	dialog.get_content_area().append(label)
	dialog.get_content_area().append(entry)
	for number, text in enumerate(("Help", "Cancel", "Save"), 1):
		dialog.add_button(text, number)
	dialog.set_default_response(3)
	# As programs mark the button they want noticed; the desktop's theme draws it in the accent colour.
	dialog.get_widget_for_response(3).add_css_class("suggested-action")
	loop = GLib.MainLoop()
	dialog.connect("response", lambda *_facts: loop.quit())
	dialog.present()
	entry.grab_focus()
	loop.run()


def qt():
	from PyQt6.QtWidgets import QApplication, QDialog, QFormLayout, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout

	program = QApplication(sys.argv[:1])
	dialog = QDialog()
	dialog.setWindowTitle(TITLE)
	outer, form, row = QVBoxLayout(dialog), QFormLayout(), QHBoxLayout()
	field = QLineEdit()
	form.addRow("File name:", field)
	outer.addLayout(form)
	for text in ("Help", "Cancel", "Save"):
		button = QPushButton(text)
		row.addWidget(button)
		if text == "Save":
			button.setDefault(True)
	outer.addLayout(row)
	dialog.show()
	field.setFocus()
	program.exec()


def gtk4bar():
	os.environ["GTK_CSD"] = "1"
	gtk4()


if __name__ == "__main__":
	{"gtk3": gtk3, "gtk4": gtk4, "gtk4bar": gtk4bar, "qt": qt}[sys.argv[1]]()

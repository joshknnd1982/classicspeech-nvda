"""Dialogs of the toolkits Linux programs are made with, for NVDA+E.

	python3 dialogs.py gtk3|gtk4|qt

The dialog has an edit field, which has the focus, and the buttons Help, Cancel and Save. Save is the default.
"""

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
	window = Gtk.Window(title=TITLE)
	box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=20, margin_bottom=20, margin_start=20, margin_end=20)
	entry = Gtk.Entry(activates_default=True)
	label = Gtk.Label(label="File name:", mnemonic_widget=entry)
	row = Gtk.Box(spacing=12)
	buttons = [Gtk.Button(label=text) for text in ("Help", "Cancel", "Save")]
	buttons[2].add_css_class("suggested-action")
	for button in buttons:
		row.append(button)
	for widget in (label, entry, row):
		box.append(widget)
	window.set_child(box)
	window.set_default_widget(buttons[2])
	loop = GLib.MainLoop()
	window.connect("close-request", lambda _window: loop.quit())
	window.present()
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


if __name__ == "__main__":
	{"gtk3": gtk3, "gtk4": gtk4, "qt": qt}[sys.argv[1]]()

#!/usr/bin/env python3
"""Lay out ClassicSpeech as an add-on for Linda, the screen reader of Sona Linux.

  python3 linux/make_addon.py OUT

OUT becomes the add-on's folder. It holds what scripts/package_addon.py puts into the add-on
for NVDA on Windows, unchanged but for two files: the manifest gets the line
"platforms = windows, linux", which Linda needs to load an add-on, and where NEWS has one, a
word on what a version means in Linda; and the user guide names Linda and says what is
different there.
"""
from __future__ import annotations

import functools
import re
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import package_addon  # noqa: E402

PLATFORMS = "platforms = windows, linux"

#: For a version whose news is about NVDA: what it means in Linda. It comes first in What's new, in Linda's Add-on Store.
NEWS = {
	"1.19": (
		"* In Linda, this version works as the one before did. It is about a change in NVDA 2027.1, which Linda does not have yet. "
		"When Linda gets it, ClassicSpeech is ready."
	),
}

#: The guide's lines that are true only on Windows: how each begins, and what stands there for Linda.
#: The name of the screen reader is changed everywhere afterwards, so NVDA here becomes Linda too.
LINES = {
	"<p>This guide is in English.": (
		"<p>This guide is in English. If a translation for your NVDA language is added later, NVDA opens it instead.</p>\n"
		"<p>This is the guide of ClassicSpeech for Linda, the screen reader of Sona Linux. Linda is the code of @NVDA@, brought to "
		"Linux, and ClassicSpeech is the same add-on as on Windows. <a href=\"#on-linux\">What is different on Linux</a> says "
		"what works in another way here, and what can't be done.</p>"
	),
	"<p>ClassicSpeech starts working when NVDA restarts after installation.": (
		"<p>ClassicSpeech starts working when Linda restarts after installation.</p>"
	),
	"<li><strong>Check for Updates...</strong>: look for a newer ClassicSpeech and install it.": (
		"<li><strong>Check for Updates...</strong>: look for a newer ClassicSpeech and read what is new in it. "
		"See <a href=\"#updates\">Updating ClassicSpeech</a>.</li>"
	),
	"<li><strong>Use Windows locale for date format</strong>": (
		"<li><strong>Use the computer's language settings for date format</strong>: use the date order of your language and "
		"region settings. If they use an order ClassicSpeech doesn't support, Numeric date format is used. Default: off.</li>"
	),
	"<p>Announced by default: Start download,": (
		"<p>Announced by default: Start download, Download completed, Edge update, Zoom changes, Remove suggestion, Site "
		"permission or content setting, and Excel autofill suggestion. The other types, such as Page loading, Back and New "
		"tab, are suppressed by default.</p>\n"
		"<p>On Linux only <strong>Page loading</strong> follows this list. Microsoft Edge for Linux sends the words of a "
		"notification without its type, and those of Page loading are the only ones ClassicSpeech knows for certain. NVDA "
		"speaks every other Edge notification as it does without ClassicSpeech. The whole list is kept, for settings you "
		"share with a computer that runs Windows.</p>"
	),
	"<tr><th scope=\"row\">System and notifications</th>": (
		"<tr><th scope=\"row\">System and notifications</th><td>The desktop's notifications, locking and unlocking the "
		"screen, screen orientation, power and battery changes, saving or reverting NVDA's configuration, and NVDA's status "
		"commands for speech mode, date and time, battery status, screen curtain, configuration profiles, audio ducking and "
		"sleep mode. The name of a workspace you switch to is spoken with the Focus and navigation voice.</td></tr>"
	),
	"<p>Each scheme, including Default, is a folder inside a folder called Schemes.": (
		"<p>Each scheme, including Default, is a folder inside a folder called Schemes. That is "
		"<strong>~/.config/linda/ClassicSpeech/Schemes</strong>, in NVDA's settings folder. Press <strong>Open schemes "
		"folder</strong> to open it in your desktop's file manager.</p>"
	),
	"<li>A scheme's folder has the scheme's name,": (
		"<li>A scheme's folder has the scheme's name, with characters Windows doesn't allow in folder names replaced by an "
		"underscore, so that a folder can be copied between Linux and Windows.</li>"
	),
	"<p>From then on, NVDA plays your sound instead of its own while": (
		"<p>From then on, NVDA plays your sound instead of its own while <strong>Enable speech and sound schemes</strong> is "
		"checked and that scheme is active. Like every scheme sound, your file is copied into the scheme's folder, in "
		"<strong>~/.config/linda/ClassicSpeech/Schemes</strong>, and only a sound in that folder replaces one of NVDA's. "
		"NVDA's own files are never changed.</p>"
	),
	"<li><strong>Add window class...</strong>": (
		"<li><strong>Add window class...</strong>: add a window class to Window classes. On Linux a window's class is the name "
		"the desktop knows its program by, such as firefox or Caja. It is the same for every window of that program. In a "
		"Wayland session it is the program's name, such as firefox. The field starts with the class of the object you were on "
		"before opening the dialog, so move to that program first, then open Speech and Sound Schemes.</li>"
	),
	"<li>Standard Windows dialogs, such as Open and Save As": (
		"<li>Dialogs of programs made with GTK 3 or Qt, such as most programs of the MATE, Xfce and KDE desktops, and their "
		"file dialogs and message boxes.</li>"
	),
	"<li>Dialogs of other programs whose buttons report the default state": (
		"<li>Dialogs of other programs whose buttons report the default state, such as LibreOffice's own dialogs.</li>"
	),
	"<p>When neither Windows nor the program reports a default button,": (
		"<p>Programs made with GTK 4, such as most programs of the GNOME desktop, never report a default button. For them, and "
		"wherever else a program reports none, ClassicSpeech looks at the dialog's buttons on the screen, the way a sighted "
		"person tells them apart: many dialogs fill their default button, or draw its border, in the accent color. If exactly "
		"one button stands out that way, you hear, for example, \"Default button Save, by appearance\". This check needs the "
		"dialog on the screen, and an X11 session or the KDE desktop: other Wayland desktops don't let a program see the "
		"screen without asking you each time, so there you hear \"No default button\". While NVDA's Screen Curtain is on, "
		"ClassicSpeech can't see the buttons, and you hear \"No default button found. Turn off Screen Curtain so ClassicSpeech "
		"can check how the buttons look.\" ClassicSpeech only compares the colors of the buttons; nothing is saved. Focus "
		"speech never uses this check.</p>"
	),
	"<p>As you move through the messages in Outlook's Inbox": (
		"<p>This part of ClassicSpeech is for Microsoft Outlook, which doesn't exist for Linux. It is in the add-on, and has "
		"nothing to do here.</p>"
	),
	"<p>NVDA asks Outlook for this as a message gets focus,": "",
	"<li><strong>Download and install</strong>": "",
	"<li><strong>Not now</strong>: nothing is downloaded.": "",
	"<li>Nothing you type changes it, and nothing you do in it changes what will be installed.</li>": (
		"<li>Nothing you type changes it.</li>"
	),
	"<li>Press <kbd>Tab</kbd> to reach the buttons,": (
		"<li>Press <kbd>Tab</kbd> to reach the Close button, or <kbd>Escape</kbd> to close the dialog.</li>"
	),
	"<p>If a release has no add-on file to install,": (
		"<p>Below the notes the dialog says how the new version gets into NVDA. On Linux ClassicSpeech comes as a package, so "
		"it never downloads or installs anything itself. Update the package the way you installed it, for example in Sona "
		"Manager. Then open <strong>Add ClassicSpeech to Linda</strong> in the applications menu, which puts the new version "
		"into Linda, and restart Linda.</p>"
	),
	"<p>Everything ClassicSpeech remembers is in one folder called ClassicSpeech": (
		"<p>Everything ClassicSpeech remembers is in one folder called ClassicSpeech, in NVDA's settings folder: "
		"<strong>~/.config/linda/ClassicSpeech</strong>. Folders whose names begin with a dot are hidden in file managers. "
		"Press <kbd>Control+L</kbd> in your file manager and type the folder's name to go there. The files and folders in it "
		"are the same as on Windows, in the same form, so the folder can be copied from one to the other.</p>"
	),
	"<tr><th scope=\"row\">settings.ini</th>": (
		"<tr><th scope=\"row\">settings.ini</th><td>Every ClassicSpeech setting: the pages of General Settings and Web / Browse "
		"Mode Settings, verbosity profiles, the Token Editor, key labels, voice profiles, and which speech and sound scheme is "
		"active. Its full name is <strong>~/.config/linda/ClassicSpeech/settings.ini</strong>. It has the same format as "
		"NVDA's own nvda.ini, and you can read it in any text editor.</td></tr>"
	),
	"<p>The add-on's program files are in a different folder,": (
		"<p>The add-on's program files are in a different folder, <strong>~/.config/linda/addons/ClassicSpeech</strong>. The "
		"command <strong>classicspeech-linda-setup</strong> puts them there; don't change that folder yourself.</p>"
	),
	"<p>Remove ClassicSpeech in NVDA's Add-on Store:": (
		"<p>Open <strong>Add ClassicSpeech to Linda</strong> in the applications menu and choose <strong>Take ClassicSpeech out "
		"of Linda</strong>, or run <strong>classicspeech-linda-setup --remove</strong> in a terminal. Then restart Linda. You "
		"can also remove it in Linda's Add-on Store: press <kbd>NVDA+N</kbd>, then choose Tools, then Add-on Store. On the "
		"Installed add-ons tab, select ClassicSpeech, press the <kbd>Applications</kbd> key, choose <strong>Remove</strong>, "
		"and restart Linda when asked.</p>"
	),
	"<li>Updating ClassicSpeech, with": (
		"<li>Updating ClassicSpeech, with Add ClassicSpeech to Linda, keeps your settings.</li>"
	),
	"<li>If you copied your settings to NVDA's system configuration,": "",
	"<li>Open nvda.ini in that folder with Notepad.": (
		"<li>Open nvda.ini in NVDA's settings folder with a text editor. If it has a line that says [classicSpeech], delete that "
		"line and every line after it, up to the next line that starts with a single [. Lines that start with [[ belong to the "
		"section, so delete them too. Save the file.</li>"
	),
	"<li>your NVDA and Windows versions;</li>": "<li>your versions of ClassicSpeech, Linda and Linux;</li>",
}

ON_LINUX = """<h2 id="on-linux">What is different on Linux</h2>
<p>Every page of the settings, every command and every kind of file is the same as on Windows. These things work in another way
or not at all:</p>
<ul>
<li>ClassicSpeech comes as a package. <strong>Add ClassicSpeech to Linda</strong> in the applications menu puts it into Linda,
updates it and takes it out again. See <a href="#updates">Updating ClassicSpeech</a> and <a href="#removing">Removing
ClassicSpeech</a>.</li>
<li>Settings and schemes are in <strong>~/.config/linda/ClassicSpeech</strong>. See <a href="#settings-storage">Where
ClassicSpeech keeps its settings</a>.</li>
<li>The default button is asked of the program itself, and GTK 4 programs don't tell it. See <a href="#default-button">Default
button</a>.</li>
<li>A window class is the name the desktop knows a program by. See <a href="#adding-entries">Adding fonts, sizes, styles and
window classes</a>.</li>
<li>Of Microsoft Edge's notifications, only Page loading follows your settings. See <a
href="#microsoft-edge-notifications">Microsoft Edge Notifications</a>.</li>
<li>Voice profiles and scheme voices use the synthesizers Linda has, such as eSpeak NG. A voice saved on Windows for a
synthesizer that isn't on this computer is kept, and isn't used here.</li>
<li>Microsoft Outlook, Microsoft Office, Notepad and File Explorer don't exist here. In your desktop's file manager,
<kbd>Control+Space</kbd> says "selected" and "not selected" the way it does in File Explorer.</li>
</ul>

"""

#: Sections about something only NVDA on Windows has, by the id of their heading, taken out with their line in the contents.
SECTIONS = ("whats-new-in-the-add-on-store",)


def for_linda(text):
	"""The screen reader by its name, with the article that goes with it. @NVDA@ stands for NVDA itself."""
	text = re.sub(r"\b([Aa])n NVDA\b", r"\1 Linda", text)
	return re.sub(r"(?<!@)\bNVDA\b(?!@)", "Linda", text).replace("@NVDA@", "NVDA")


def replace_once(text, old, new):
	if text.count(old) != 1:
		sys.exit(f"Expected this once, and found it {text.count(old)} times: {old!r}")
	return text.replace(old, new)


def manifest(text):
	version = re.search(r"^version = .*$", text, re.MULTILINE)
	if version is None or re.search(r"^platforms\s*=", text, re.MULTILINE):
		sys.exit("The manifest has no line that begins with: version =, or it names platforms already.")
	text = replace_once(text, version[0], version[0] + "\n" + PLATFORMS)
	description = re.search(r"^description = .*$", text, re.MULTILINE)
	text = replace_once(text, description[0], for_linda(description[0]))
	news = NEWS.get(version[0].partition("=")[2].strip())
	return replace_once(text, 'changelog = """', f'changelog = """{news}\n') if news else text


def guide(text):
	lines = text.split("\n")
	for beginning, new in LINES.items():
		found = [index for index, line in enumerate(lines) if line.startswith(beginning)]
		if len(found) != 1:
			sys.exit(f"The guide has {len(found)} lines, not one, that begin with: {beginning}")
		lines[found[0]] = new or None
		lines = [line for line in lines if line is not None]
	text = "\n".join(lines)
	for section in SECTIONS:
		text, count = re.subn(rf'<h3 id="{section}">.*?(?=<h[23] )', "", text, flags=re.DOTALL)
		text, entries = re.subn(rf'<li><a href="#{section}">[^\n]*</li>\n', "", text)
		if (count, entries) != (1, 1):
			sys.exit(f"The guide's section {section} is not where it was.")
	# A list whose entries all went, and the line that led to it.
	text = replace_once(text, "<p>Then choose one of its buttons:</p>\n<ul>\n</ul>\n", "")
	text = replace_once(text, "File Explorer's list of files", "your file manager's list of files")
	text = replace_once(text, '<h2 id="opening-this-guide">', ON_LINUX + '<h2 id="opening-this-guide">')
	entry = '<li><a href="#opening-this-guide">'
	text = replace_once(text, entry, '<li><a href="#on-linux">What is different on Linux</a></li>\n' + entry)
	return for_linda(text)


def make(out):
	version = package_addon.release_notes_version(package_addon.RELEASE_NOTES)
	# Nix gives every file the date 1970, which a zip file can't hold.
	package_addon.zipfile.ZipFile = functools.partial(zipfile.ZipFile, strict_timestamps=False)
	with tempfile.TemporaryDirectory() as work:
		package_addon.DIST = Path(work)
		sys.argv = ["package_addon.py", "--version", version]
		package_addon.main()
		with zipfile.ZipFile(Path(work) / package_addon.package_filename(version)) as archive:
			archive.extractall(out)
	for path, change in ((out / "manifest.ini", manifest), (out / "doc" / "en" / "readme.html", guide)):
		text = path.read_text(encoding="utf-8")
		path.write_text(change(text), encoding="utf-8", newline="\n")


if __name__ == "__main__":
	if len(sys.argv) != 2:
		sys.exit("usage: make_addon.py OUT")
	make(Path(sys.argv[1]))

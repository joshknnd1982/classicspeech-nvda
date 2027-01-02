"""ClassicSpeech in a real, running Linda: its windows by keyboard, and what is said with different settings of it.

Copied into Linda's folder tests/linux and run in her own test rig, beside lindaRig.py. See .github/workflows/nix.yml.
"""

import json
import math
import re
import struct
import sys
import time
import wave
from pathlib import Path

import desktopSession
import pytest
from lindaRig import Session, configFolder, plain
from webSession import startFirefox

pytestmark = pytest.mark.rigSession("x11")

HERE = Path(__file__).resolve().parent
PROGRAMS = HERE / "classicspeechPrograms"
PAGE = "classicspeechGarden.html"
#: Facts about the control that has the keyboard, in one of Linda's own windows, as Linda and as wx know it.
CONTROL = """
import api, controlTypes, wx
from linuxPlatform import ownGui
# wx loses track of the focus once a menu has been open; Linda asks GTK.
focus, window = api.getFocusObject(), ownGui._focusAndItsParent()[0]
def given(window):
	# The name ClassicSpeech gave a control that has none of its own.
	from globalPlugins._speech_core import linda
	kinds = (wx.TextCtrl, wx.ListBox, wx.ListCtrl, wx.TreeCtrl, wx.Choice, wx.ComboBox)
	name = window.GetName() if isinstance(window, kinds) else ""
	return "" if name in linda._WX_NAMES else name.replace("&", "").rstrip(": ")
result = {
	"name": focus.name, "role": focus.role.displayString, "value": focus.value,
	"states": sorted(state.displayString for state in focus.states),
	"position": [focus.positionInfo.get("indexInGroup"), focus.positionInfo.get("similarItemsInGroup")],
	"description": focus.description, "kind": type(window).__name__, "given": given(window), "id": window.GetId() if window else None,
	"window": wx.GetTopLevelParent(window).GetTitle() if window else None,
}
# Linda keeps what was read until her next pass ends. A value read here would hide its change in that pass.
import baseObject
baseObject.AutoPropertyObject.invalidateCaches()
"""


@pytest.fixture
def start(desktop, tmp_path):
	"""start(...) gives a Session with ClassicSpeech in it; every one of them is stopped at the end."""
	sessions = []

	def make(config=None, *, files=None, more="", replace=None, **options):
		if config is None:
			config = configFolder(
				tmp_path / f"config{len(sessions)}", files=files, replace=replace,
				more="[keyboard]\nNVDAModifierKeys = 6\n" + more)
		sessions.append(Session(desktop, tmp_path, config, **options))
		sessions[-1].key = "Insert"
		return sessions[-1]
	yield make
	for session in sessions:
		session.close()


def tone(path, hz, seconds=0.1):
	"""A short WAV sound."""
	with wave.open(str(path), "wb") as f:
		f.setnchannels(1)
		f.setsampwidth(2)
		f.setframerate(22050)
		f.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(6.28318 * hz * n / 22050))) for n in range(int(22050 * seconds))))
	return str(path)


def press(session, *chords, wait=0.4, until="", patience=1.0):
	"""What came of the keys, in words. until: words that are waited for, after a long text for example."""
	mark = session.mark()
	session.press(*chords)
	deadline = time.monotonic() + (25 if until else patience)
	while time.monotonic() < deadline and not (tight(until) in tight(session.speech(mark)) if until else session.records(mark)):
		time.sleep(0.05)
	return session.quiet(mark, wait)


#: NVDA itself has no words for two of its states, and says so in the log when all are listed.
NAMELESS_STATES = (r"No translation mapping for: (4398046511104|17592186044416)\b",)


def tight(text):
	"""Words to look for in speech, whatever Linda does with spaces, signs and quotation marks."""
	text = plain(text if isinstance(text, str) else " ".join(text)).replace("+", "plus")
	return text.replace("'", "").replace(" ", "")


def choose(session, *path):
	"""Linda+N, and then each entry by the down arrow, as somebody does who does not know the letters."""
	print("  menu:", " > ".join(path))
	said = press(session, session.key + "+n", wait=0.8)
	for entry in path:
		for _count in range(30):
			if any(plain(entry) in plain(line) for line in said):
				break
			said = press(session, "Down")
		else:
			raise AssertionError(f"{entry} is not in the menu; the last words were {said}")
		print("    heard:", said)
		said = press(session, "Return", wait=0.8)
	print("    then:", said)
	return said


def control(session):
	return session.run(CONTROL)


def walk(session, *, limit=90):
	"""Every control the Tab key comes to, once round, with what is said there. Each must have a name that is said."""
	first, stops, nameless = control(session), [], []
	while True:
		mark = session.mark()
		said = press(session, "Tab", wait=0.3)
		here = control(session)
		names = [name for name in ((here["name"] or "").rstrip(":. "), here["given"]) if name.strip()]
		deadline = time.monotonic() + 25
		while any(tight(name) not in tight(said) for name in names) and time.monotonic() < deadline:
			said = session.quiet(mark, 0.5)
		stops.append(here)
		print(f"    Tab: {said}   [{here['kind']}]")
		if not names or any(tight(name) not in tight(said) for name in names):
			nameless.append({**here, "said": said})
		if here["id"] == first["id"]:
			break
		assert len(stops) < limit, "the Tab key does not come back to where it began"
	assert not nameless, f"controls whose name is not said: {json.dumps(nameless, indent=1)}"
	return stops


def tab_to(session, words):
	"""Tab until these words are said."""
	for _count in range(60):
		said = press(session, "Tab", wait=0.25)
		if plain(words) in plain(" ".join(said)):
			return
	raise AssertionError(f"no {words}")


def new_choice(session, key="Down"):
	"""Choose something else in the list that has the keyboard. The new choice must be said."""
	before = control(session)
	mark = session.mark()
	said = press(session, key, wait=0.8, patience=3.0)
	here = control(session)
	if here["value"] == before["value"]:
		return ""
	deadline = time.monotonic() + 10
	while tight(here["value"] or "") not in tight(said) and time.monotonic() < deadline:
		said = session.quiet(mark, 0.5)
	print(f"    {before['name']} {key}, from {before['value']} to {here['value']}: {said}")
	assert here["name"] == before["name"], (before, here)
	assert here["value"] and tight(here["value"]) in tight(said), (here, said, session.log[-6000:])
	return here["value"]


def change(session, words, **options):
	tab_to(session, words)
	return new_choice(session, **options)


def lists(session, *, limit=90):
	"""Another choice in every list the Tab key comes to, and back again. All must be said."""
	first, names = control(session), []
	for _count in range(limit):
		press(session, "Tab", wait=0.25)
		here = control(session)
		if here["id"] == first["id"]:
			return names
		# Its last entry looks for other synthesizers; test_previews does that.
		if here["role"] != "combo box" or here["name"].startswith("Synthesizer"):
			continue
		names.append(here["name"])
		if new_choice(session, "Down"):
			assert new_choice(session, "Up") == here["value"], here
		elif new_choice(session, "Up"):
			assert new_choice(session, "Down") == here["value"], here
		else:
			print(f"    {here['name']} has only {here['value']}")
	raise AssertionError("the Tab key does not come back to where it began")


def all_have_room(session):
	"""The voice controls in Speech and Sound Schemes are as large as they need to be, once they are laid out."""
	squeezed = inside(session, """
import wx
dialog = next(window for window in wx.GetTopLevelWindows() if type(window).__name__ == "SpeechSoundSchemesDialog")
result = [
	[type(one).__name__, one.GetName(), list(one.GetSize()), list(one.GetBestSize())]
	for one in dialog.itemsPanel.voicePanel.GetChildren() if one.IsShown() and (one.GetSize().height < one.GetBestSize().height or type(one).__name__ == "CheckBox" and one.GetSize().width < one.GetBestSize().width)]
""")
	assert not squeezed, f"controls without the room they need on the screen: {squeezed}"


def pages(session, name, each=walk):
	"""Every category of a window with a list of categories, and every control of each."""
	count = session.run("from linuxPlatform import ownGui\nresult = ownGui.focusedListCtrl().GetItemCount()")
	print(f"  {name}: {count} categories")
	press(session, "Home")
	walked = {}
	for number in range(count):
		if number:
			said = press(session, "Down")
		else:
			said = press(session, "Down", "Up")
		here = control(session)
		print(f"  page {number + 1}: {said}")
		assert here["name"] and tight(here["name"]) in tight(said), (here, said)
		walked[here["name"]] = each(session)
	return walked


def settings(session):
	"""The add-on's own settings file."""
	path = session.settings / "ClassicSpeech" / "settings.ini"
	return path.read_text(encoding="utf-8") if path.exists() else ""


#: Some of the add-on's own modules, by short names, for lines that run in Linda.
MODULES = """
import config, globalPluginHandler
from globalPlugins._speech_core import settings_file, nvda_settings_backup, linda
from globalPlugins._speech_core.schemes import store
from globalPlugins._speech_core.settings import (
	profile_config, misc_config, number_processing_config as numbers, hotkeys_config, menus_config, advanced_config)
from globalPlugins._speech_core.settings.text import config as text
from globalPlugins._speech_core.settings.web import summary_config, mode_indication_config, heading_continuity_config
plugin = next(one for one in globalPluginHandler.runningPlugins if type(one).__module__ == "globalPlugins.classicSpeech")
"""


def inside(session, code, **options):
	return session.run(MODULES + code, **options)


def profile(session, name):
	"""Make a verbosity profile the active one, as the window does."""
	inside(session, f"""
profile_config._set_active_profile_name({name!r})
profile_config._apply_profile_behavior_runtime(
	profile_config._clone_profile_from_manager({name!r}), profile_config._get_profile_behavior({name!r}))
profile_config._apply_profile_live({name!r})
""")


def scheme(session, items, enabled=True):
	"""Sounds and voices for items of the active scheme, as Speech and Sound Schemes keeps them."""
	inside(session, f"""
one = store.SchemeStore()
one.enabled = {enabled!r}
for name, item in {items!r}.items():
	one.set_item(name, item) if item else one.clear_item(name)
one.apply()
one.mark_applied()
""")


# It is there

def test_loadsWithItsCommands(start):
	session = start()
	facts = inside(session, """
import addonHandler, inputCore, api
found, others = {}, {}
for category, scripts in inputCore.manager.getAllGestureMappings(obj=api.getFocusObject(), ancestors=[]).items():
	for name, info in scripts.items():
		mine = info.moduleName == "globalPlugins.classicSpeech"
		for gesture in info.gestures if not mine else (info.gestures or [""]):
			keys = "+".join(sorted(gesture.lower().partition(":")[2].split("+")))
			(found if mine else others).setdefault(keys, []).append([category, name])
taken = {keys: others[keys] for keys in found if keys and keys in others}
addon = next(one for one in addonHandler.getRunningAddons() if one.name == "ClassicSpeech")
result = {"version": addon.manifest["version"], "hook": plugin._speechHookRegistered, "found": found, "taken": taken, "linux": linda.ACTIVE}
""")
	print(json.dumps(facts, indent=1))
	assert facts["linux"] and facts["hook"]
	assert {
		"nvda+tab", "e+nvda", "nvda+shift+u", "f11+shift", "f12+shift", "control+f11+shift", "control+f12+shift", "f12", "h+nvda+shift",
	} <= set(facts["found"]), facts["found"].keys()
	assert len(sum(facts["found"].values(), [])) == 18, facts["found"]
	# Its command for the current object takes the place of Linda's, as it does in NVDA.
	assert set(facts["taken"]) == {"nvda+tab"} and [one[0] for one in facts["taken"]["nvda+tab"]] == ["System focus"], facts["taken"]
	for line in session.log.splitlines():
		if "ClassicSpeech" in line or "classicSpeech" in line:
			print("  log:", line[:300])
	session.end()


def test_theUserGuideOpens(start, tmp_path):
	session = start()
	inside(session, """
from linuxPlatform import files
opened = plugin._opened = []
files.startfile = lambda path, operation=None: opened.append(str(path))
from globalPlugins._speech_core import user_guide
user_guide.open_user_guide()
""")
	opened = inside(session, "result = plugin._opened")
	assert opened == [str(session.settings / "addons" / "ClassicSpeech" / "doc" / "en" / "readme.html")]
	guide = Path(opened[0]).read_text(encoding="utf-8")
	assert "~/.config/linda/ClassicSpeech/Schemes" in guide and "APPDATA" not in guide
	session.end()


# Its windows, by keyboard

def test_generalSettings(start):
	session = start()
	said = choose(session, "Preferences", "ClassicSpeech", "General Settings")
	assert "classicspeech settings" in plain(" ".join(said)) and "categories" in plain(" ".join(said)), said
	walked = pages(session, "General Settings")
	assert list(walked) == [
		"Verbosity", "Token Editor", "Speech Timing", "Text Processing", "Number Processing", "Document Reading / Proofing", "Menus",
		"Key Labels", "Hotkeys", "Misc", "Advanced"]
	dates = [one["name"] for one in walked["Number Processing"]]
	assert "Use the computer's language settings for date format" in dates, dates
	press(session, "Escape")
	session.end()


def test_aChangeInGeneralSettingsIsHeardAndKept(start):
	session = start()
	choose(session, "Preferences", "ClassicSpeech", "General Settings")
	for _count in range(3):
		said = press(session, "Tab")
		if "combo box" in plain(" ".join(said)):
			break
	print("  the profile:", said)
	assert "beginner" in plain(" ".join(said)), said
	print("  down:", press(session, "Down"))
	said = press(session, "Down")
	print("  down:", said)
	assert "advanced" in plain(" ".join(said)), said
	mark = session.mark()
	session.press("Return")
	session.heard("Press me", since=mark)
	print("  after OK:", session.quiet(mark))
	assert "defaultProfile = Advanced" in (settings(session) or inside(session, "config.conf.save()") or settings(session)), settings(session)
	said = press(session, "Tab")
	print("  a check box with Advanced:", said)
	assert "enable sound" in plain(" ".join(said)) and "check box" not in plain(" ".join(said)), said
	press(session, "shift+Tab")
	session.end()
	again = start(session, app=False)
	assert inside(again, "result = config.conf['classicSpeech']['defaultProfile']") == "Advanced"
	print((again.settings / "ClassicSpeech" / "settings.ini").read_text(encoding="utf-8"))
	again.end()


def test_theTokenEditor(start):
	"""The keys of the token editor: another order, another word for a role, and a role that is not said."""
	session = start()
	choose(session, "Preferences", "ClassicSpeech", "General Settings")
	print("  the page:", press(session, "Down"))
	print("  the order:", press(session, "Tab", until="Spoken token sequence"))
	said = press(session, "control+Down")
	print("  Control+Down:", said, control(session)["position"])
	assert "name" in plain(" ".join(said)), said
	print("  the roles:", press(session, "Tab"))

	def find(name):
		for _count in range(40):
			if (control(session)["name"] or "").startswith(name + ","):
				return
			said = press(session, "Down", wait=0.15)
		raise AssertionError((name, said))
	find("button")
	print("  F2:", press(session, "F2", wait=0.8))
	session.desktop.typeText("knob")
	said = press(session, "Return", wait=0.8)
	print("  Enter:", said)
	assert "knob" in plain(" ".join(said)), said
	print("  Shift+F10:", press(session, "shift+F10", wait=0.8), press(session, "Down"), press(session, "Down"), press(session, "Escape"))
	find("check box")
	said = press(session, "space")
	print("  Space:", said)
	assert "not checked" in plain(" ".join(said)), said
	mark = session.mark()
	session.press("alt+o")
	session.heard("knob", since=mark)
	print("  after OK:", session.quiet(mark))
	assert "knob press me" in plain(" ".join(session.speech(mark))), session.speech(mark)
	said = press(session, "Tab")
	print("  Tab:", said)
	assert "enable sound not checked" in plain(" ".join(said)), said
	session.end()


def test_webSettings(start):
	session = start()
	said = choose(session, "Preferences", "ClassicSpeech", "Browse Mode Settings")
	assert "web / browse mode settings" in plain(" ".join(said)), said
	walked = pages(session, "Web / Browse Mode Settings")
	assert "Page Summary" in walked and "Microsoft Edge Notifications" in walked, list(walked)
	press(session, "Escape")
	session.end()


def test_voiceProfilesWindow(start):
	session = start(replace={"synth =": "synth = espeak"})
	said = choose(session, "Preferences", "ClassicSpeech", "Voice Profiles")
	assert "classicspeech voice profiles" in plain(" ".join(said)), said
	walked = pages(session, "Voice Profiles")
	assert list(walked) == [
		"Focus and navigation", "Review and object navigation", "Mouse", "Keyboard entry", "System and notifications",
		"Document and web formatting"]
	press(session, "Escape")
	session.end(allowed=NAMELESS_STATES)


def test_schemesWindow(start):
	session = start(replace={"synth =": "synth = espeak"})
	said = choose(session, "Preferences", "ClassicSpeech", "Speech and Sound Schemes")
	assert "speech and sound schemes" in plain(" ".join(said)), said
	walk(session)
	names = []
	for _count in range(60):
		here = control(session)
		if here["kind"] == "TreeCtrl":
			break
		press(session, "Tab", wait=0.2)
	print("  the tree of items:")
	press(session, "Home")
	for _count in range(16):
		said = press(session, "Down", wait=0.3)
		here = control(session)
		if here["name"] in names:
			break
		print("    Down:", said)
		assert here["name"] and tight(here["name"]) in tight(said), (here, said)
		names.append(here["name"])
	assert names[-1] == "Linda sounds" and len(names) > 10, names
	print("    Home:", press(session, "Home"))
	print("    Right:", press(session, "Right"), press(session, "Down"), press(session, "Down"))
	walk(session)
	print("  with a voice of its own:")
	for _count in range(40):
		press(session, "Tab", wait=0.2)
		if control(session)["kind"] == "CheckBox":
			break
	print("    Space:", press(session, "space", wait=0.8))
	walk(session)
	all_have_room(session)
	press(session, "Escape")
	session.end(allowed=NAMELESS_STATES)


def test_theSchemesFolderOpens(start):
	session = start()
	inside(session, """
from linuxPlatform import files
opened = plugin._opened = []
files.startfile = lambda path, operation=None: opened.append(str(path))
""")
	choose(session, "Preferences", "ClassicSpeech", "Speech and Sound Schemes")
	for _count in range(20):
		said = press(session, "Tab", wait=0.25)
		if "open schemes folder" in plain(" ".join(said)):
			break
	press(session, "space")
	assert inside(session, "result = plugin._opened") == [str(session.settings / "ClassicSpeech" / "Schemes")]
	press(session, "Escape")
	session.end(allowed=NAMELESS_STATES)


# What is said

def test_verbosityInAProgram(start):
	session = start()
	heard = {}
	for name in ("Beginner", "Intermediate", "Advanced"):
		profile(session, name)
		press(session, "shift+Tab")
		heard[name] = []
		print(f"  {name}:")
		for _count in range(12):
			said = press(session, "Tab", wait=0.35)
			print("    Tab:", said)
			heard[name].append(plain(" ".join(said)))
		desktopSession.activate("Fixture window")
		inside(session, "import api\napi.getFocusObject()")
		for _count in range(12):
			session.press("shift+Tab", gap=0.05)
		session.quiet(session.mark(), 0.6)
	def line(name, words):
		return next((one for one in heard[name] if words in one), "")
	assert "press me button" in line("Beginner", "press me")
	assert "does nothing" in line("Beginner", "press me") and "does nothing" not in line("Intermediate", "press me")
	assert "button" in line("Intermediate", "press me") and "button" not in line("Advanced", "press me")
	assert "check box" in line("Intermediate", "enable sound") and "check box" not in line("Advanced", "enable sound")
	assert "not checked" in line("Advanced", "enable sound")
	assert "1 of 3" in line("Beginner", "fruit") and "1 of 3" not in line("Advanced", "fruit")
	# Shortcut keys have a page of their own, for all profiles.
	assert "alt plus p" in line("Advanced", "press me")
	inside(session, "hotkeys_config._set_hotkey_mode('off')")
	said = press(session, "Tab") + press(session, "shift+Tab")
	while "press me" not in plain(" ".join(said)):
		said = press(session, "shift+Tab")
	print("  without shortcut keys:", said)
	assert "alt" not in plain(" ".join(said)), said
	session.end()


def test_positionsAndMenus(start):
	session = start()
	for mode in ("each", "first", "off"):
		inside(session, f"""
behavior = profile_config._get_profile_behavior("Beginner")
behavior["positionMode"] = {mode!r}
profile_config._save_profile_behavior("Beginner", behavior)
profile_config._apply_profile_behavior_runtime(profile_config._clone_profile_from_manager("Beginner"), behavior)
profile_config._apply_profile_live("Beginner")
""")
		print(f"  position {mode}:")
		said = press(session, "alt+f", wait=0.8)
		print("    Alt+F:", said)
		lines = [press(session, "Down") for _count in range(3)]
		print("    Down:", *lines)
		places = [bool(re.search(r"\d of \d", plain(" ".join(one)))) for one in (said, *lines)]
		assert places == {"each": [True] * 4, "first": [True] + [False] * 3, "off": [False] * 4}[mode], (mode, places)
		left = press(session, "Escape", wait=0.8)
		print("    Escape:", left)
		if mode == "each":
			assert "entering menu" in plain(" ".join(said)) and "leaving menu" in plain(" ".join(left)), (said, left)
		press(session, "Escape")
	session.end()


def test_defaultButtonIsSaidWithDialogs(start):
	session = start()
	inside(session, "misc_config._set_default_button_enabled(True)")
	session.desktop.startApp([sys.executable, str(PROGRAMS / "dialogs.py"), "gtk3"], title="Save the letter")
	mark = session.mark()
	desktopSession.activate("Save the letter")
	print("  the dialog:", session.quiet(mark, 1.0))
	lines = [press(session, "Tab") for _count in range(3)]
	print("  buttons:", *lines)
	assert "default" in plain(" ".join(lines[2])) and "default" not in plain(" ".join(lines[0] + lines[1])), lines
	session.end()


@pytest.mark.parametrize("toolkit", ["gtk3", "gtk4", "gtk4bar", "qt"])
def test_defaultButtonOnRequest(start, toolkit):
	session = start()
	session.desktop.startApp([sys.executable, str(PROGRAMS / "dialogs.py"), toolkit], title="Save the letter")
	mark = session.mark()
	desktopSession.activate("Save the letter")
	print("  the dialog:", session.quiet(mark, 1.0))
	if toolkit.startswith("gtk4"):
		print("  what is seen:", inside(session, """
import api
from globalPlugins._speech_core import dialog_helpers, default_button_appearance as appearance
dialog = dialog_helpers.get_dialog_ancestor(api.getFocusObject())
capture = appearance._get_capture()
result = [dialog and dialog.name]
for button in dialog_helpers._dialog_buttons(dialog) if dialog else ():
	place = linda.place_on_screen(button)
	result.append([button.name, place, appearance._fill_color(capture(*place)) if place else None])
"""))
	heard = []
	for place in ("the edit field", "Help", "Cancel", "Save"):
		if heard:
			print("    Tab:", press(session, "Tab"))
		heard.append(plain(" ".join(press(session, session.key + "+e", wait=0.8))))
		print(f"    Linda+E in {place}: {heard[-1]}")
	expected = "default button save"
	assert heard[0].startswith(expected), heard
	assert all(one.startswith(expected) for one in heard), heard
	session.end()


def test_defaultButtonOfLindasOwnDialogs(start):
	session = start()
	press(session, session.key + "+q", wait=1.0)
	said = press(session, session.key + "+e", wait=0.8)
	print("  exit dialog:", said)
	assert "default button ok" in plain(" ".join(said)), said
	press(session, "Tab", "Tab")
	said = press(session, session.key + "+e", wait=0.8)
	print("  on another button:", said)
	assert "default button ok" in plain(" ".join(said)), said
	press(session, "Escape", wait=0.8)
	choose(session, "Preferences", "Settings")
	said = press(session, session.key + "+e", wait=0.8)
	print("  settings:", said)
	assert "default button ok" in plain(" ".join(said)), said
	press(session, "Escape", wait=0.8)
	said = press(session, session.key + "+e", wait=0.8)
	print("  no dialog:", said)
	assert "no default button" in plain(" ".join(said)), said
	session.end()


def test_currentObjectAndHistory(start):
	session = start()
	said = press(session, session.key + "+Tab", wait=0.8)
	print("  Linda+Tab:", said)
	assert "press me button" in plain(" ".join(said)), said
	time.sleep(0.8)
	said = press(session, session.key + "+Tab", session.key + "+Tab", wait=1.0)
	print("  twice:", said)
	clip = desktopSession.readClipboard()
	print("  clipboard:", clip)
	assert "Press me" in clip
	press(session, "Tab")
	print("  Tab, Tab:", press(session, "Tab"))
	for key in ("shift+F11", "shift+F11", "shift+F12", "control+shift+F11", "control+shift+F12", "shift+F11", "F12"):
		said = press(session, key, wait=0.6)
		print(f"  {key}: {said}")
		assert said, key
	said = press(session, session.key + "+shift+h", wait=1.0)
	print("  history window:", said)
	assert "speech history" in plain(" ".join(said)), said
	said = press(session, "Up")
	print("  Up:", said)
	walk(session)
	press(session, "Escape")
	session.end()


def test_numbersDatesAndText(start):
	session = start(env={"LC_ALL": "C.UTF-8"})
	print("  date pattern:", inside(session, "result = linda.short_date_pattern()"))
	patterns = inside(session, """
from globalPlugins._speech_core.processors import numbers as processor
from linuxPlatform import posixLocale
result, native = {}, posixLocale.formatDate
for name, form in {"us": "%m/%d/%Y", "gb": "%d/%m/%Y", "de": "%d.%m.%Y", "iso": "%Y-%m-%d", "short": "%d/%m/%y"}.items():
	posixLocale.formatDate = lambda _locale, date, *_others, _form=form: date.strftime(_form)
	result[name] = [linda.short_date_pattern(), processor._get_windows_short_date_pattern()]
posixLocale.formatDate = native
""")
	print("  patterns:", patterns)
	assert patterns["us"][0] == "MM/dd/yyyy" and patterns["gb"][0] == "dd/MM/yyyy" and patterns["de"][0] == "dd.MM.yyyy", patterns
	assert patterns["iso"][0] == "yyyy-MM-dd" and patterns["short"][0] == "dd/MM/yy", patterns
	inside(session, """
numbers._set_number_processing_mode("pairs")
numbers._set_phone_number_processing_mode("groupedDigits")
numbers._set_currency_processing_mode("dollarsAndCents")
numbers._set_ordinal_processing_mode("words")
numbers._set_numeric_date_processing_mode("some")
result = [numbers.get_number_processing_mode(), numbers.get_phone_number_processing_mode(), numbers.get_currency_processing_mode(),
	numbers.get_ordinal_processing_mode(), numbers.get_numeric_date_processing_mode()]
""")
	startFirefox(session.desktop, PAGE)
	session.quiet(session.mark(), 2.0)
	press(session, "control+Home")
	said = []
	for _count in range(12):
		said += press(session, "Down")
	print("  the page:", *said, sep="\n    ")
	text = plain(" ".join(said))
	assert "september eighteenth" in text and "five dollars and twenty five cents" in text and "twenty second" in text, text
	assert "one eight hundred" in text, text
	session.end()


# The web

def test_pageSummaryPageReadyAndModes(start):
	session = start()
	# Twice, as the window does it: at a change and at OK. The first value that is ever
	# written to such a part of the settings only makes the part.
	inside(session, """
for _time in range(2):
	summary_config.set_notify_when_page_ready(True)
	summary_config.set_page_ready_message("The page is here")
	summary_config.set_include_document_title(True)
	summary_config.set_page_load_summary_mode("afterReady")
	mode_indication_config.set_focus_mode_message("Now typing")
	mode_indication_config.set_browse_mode_message("Now reading")
# The words are for people who turned Linda's two sounds for the modes off.
config.conf["virtualBuffers"]["passThroughAudioIndication"] = False
""")
	mark = session.mark()
	startFirefox(session.desktop, PAGE)
	session.heard("The page is here", since=mark, timeout=30)
	print("  page load:", *session.quiet(mark, 4.0), sep="\n    ")
	said = press(session, session.key + "+shift+u", wait=1.0)
	print("  Linda+Shift+U:", said)
	assert "2 headings" in plain(" ".join(said)) or "3 headings" in plain(" ".join(said)), said
	assert "garden page" in plain(" ".join(said)), said
	press(session, "control+Home")
	for key in ("h", "h", "k", "l", "t"):
		print(f"  {key}: {press(session, key)}")
	press(session, "control+Home")
	assert "name" in plain(" ".join(press(session, "f")))
	said = press(session, "Return", wait=1.0)
	print("  Enter in the edit field:", said)
	assert "now typing" in plain(" ".join(said)), said
	said = press(session, "Escape", wait=1.0)
	print("  Escape:", said)
	assert "now reading" in plain(" ".join(said)), said
	inside(session, "plugin._unregister_speech_hook()")
	print("  Linda alone, Control+Home, F, Enter, Escape:", *[press(session, key, wait=1.0) for key in ("control+Home", "f", "Return", "Escape")])
	session.end()


def test_verbosityOnAPage(start):
	session = start()
	startFirefox(session.desktop, PAGE)
	session.quiet(session.mark(), 2.0)
	heard = {}
	for name in ("Beginner", "Advanced"):
		profile(session, name)
		press(session, "control+Home")
		heard[name] = [press(session, key) for key in ("h", "k", "Down", "x", "b", "b", "Tab", "Tab")]
		print(f"  {name}:", *heard[name], sep="\n    ")
		assert "heading" in plain(" ".join(heard[name][0])), heard[name][0]
	session.press("control+Home")
	press(session, "f")
	said = press(session, session.key + "+e", wait=1.0)
	print("  Linda+E in the form:", said)
	assert "default button order now" in plain(" ".join(said)), said
	session.end()


# Voices and sounds

def test_voicesForKindsOfSpeech(start, tmp_path):
	session = start(replace={"synth =": "synth = espeak"}, more="speakTypedCharacters = 2\n")
	inside(session, """
import synthDriverHandler
from globalPlugins._speech_core.settings.voice_profiles_config import VoiceProfileStore
one = VoiceProfileStore(synthDriverHandler.getSynth())
for profile_id, pitch in (("focusNavigation", 80), ("keyboardEntry", 20), ("reviewObjectNavigation", 30), ("systemNotifications", 10)):
	one.set_value(profile_id, "pitch", pitch)
one.apply()
one.mark_applied()
""")

	def pitches(mark):
		return [(one["parts"], one["pitch"]) for one in session.records(mark) if one["kind"] == "speech" and any(isinstance(part, str) and part.strip() for part in one["parts"])]
	usual = inside(session, "import synthDriverHandler\nresult = synthDriverHandler.getSynth().pitch")
	heard = {}
	for name, keys in {
		"focusNavigation": ("Tab",), "reviewObjectNavigation": ("Insert+KP_5",), "systemNotifications": ("Insert+s",),
		"no category": ("Insert+t",),
	}.items():
		mark = session.mark()
		session.press(*keys)
		session.quiet(mark, 0.8)
		heard[name] = pitches(mark)
		print(f"  {name}: {heard[name]}")
	press(session, "Insert+s", "Insert+s", "Insert+s")
	for _count in range(5):
		press(session, "Tab", wait=0.2)
		if control(session)["role"] == "edit":
			break
	# So that the letter does not take the place of selected text, which is said too.
	press(session, "End")
	mark = session.mark()
	session.press("x")
	session.quiet(mark, 0.8)
	heard["keyboardEntry"] = pitches(mark)
	print(f"  keyboardEntry: {heard['keyboardEntry']}")
	for name, pitch in (("focusNavigation", 80), ("reviewObjectNavigation", 30), ("systemNotifications", 10), ("keyboardEntry", 20)):
		assert heard[name] and all(one[1] == pitch for one in heard[name]), (name, heard[name])
	assert inside(session, "import synthDriverHandler\nresult = synthDriverHandler.getSynth().pitch") == usual
	session.end()


def test_aProgramWithItsOwnProfile(start):
	"""The user goes to a program with a configuration profile of its own, and back, while a voice profile is speaking."""
	session = start(replace={"synth =": "synth = espeak"}, files={
		"profiles/letters.ini": "schemaVersion = 25\n[speech]\n\t[[espeak]]\n\t\tpitch = 65\n",
		"profileTriggers.ini": "[triggersToProfiles]\napp:letters = letters\n"})
	session.desktop.startApp([sys.executable, str(PROGRAMS / "letters.py")], title="My letters")
	session.quiet(session.mark(), 1.0)
	desktopSession.activate("Fixture window")
	session.quiet(session.mark(), 1.0)
	# The voice is slow, so that it is still speaking when the other window comes.
	inside(session, """
import synthDriverHandler
from globalPlugins._speech_core.settings.voice_profiles_config import VoiceProfileStore
one = VoiceProfileStore(synthDriverHandler.getSynth())
for name, value in (("pitch", 80), ("rate", 0)):
	one.set_value("focusNavigation", name, value)
one.apply()
one.mark_applied()
witness.switches = []
witness.switched = lambda **_others: witness.switches.append([getattr(one, "name", None) for one in config.conf.profiles])
config.post_configProfileSwitch.register(witness.switched)
""")
	names = "result = [getattr(one, 'name', None) for one in config.conf.profiles]"
	switches = "result, witness.switches[:] = list(witness.switches), []"
	title = "import synthDriverHandler\nresult = synthDriverHandler.getSynth().pitch"
	usual = inside(session, title)
	assert usual not in (65, 80)

	def speaking(*keys):
		"""Something said in the voice profile's voice after the keys, and not yet to its end."""
		mark = session.mark()
		session.press(*keys)
		session.wait(lambda: any(one["kind"] == "speech" and one["pitch"] == 80 for one in session.records(mark)), mark, "the slow voice")

	def go(window, before, during, after, pitch):
		"""To another window in the middle of it: which profiles are on before, as Linda's other parts are told, and afterwards."""
		assert inside(session, names) == before, "the voice was not speaking any more"
		mark = session.mark()
		desktopSession.activate(window)
		print(f"  {window}:", session.quiet(mark, 1.5))
		told = inside(session, switches)
		print("    the profiles as Linda's other parts were told:", told)
		assert told[:1] == [during]
		session.press("control")
		session.quiet(session.mark(), 0.5)
		assert inside(session, names) == after
		assert inside(session, title) == pitch

	press(session, "Tab", wait=0.5)
	session.press("control")
	inside(session, switches)
	speaking("shift+Tab")
	go("My letters", [None, None], [None, "letters", None], [None, "letters"], 65)
	speaking("Tab")
	go("Fixture window", [None, "letters", None], [None, None], [None], usual)
	# By hand, as with a key that Linda's Input Gestures window gave to a profile.
	speaking("Tab")
	assert inside(session, "config.conf.manualActivateProfile('letters')\n" + names) == [None, "letters", None]
	assert inside(session, "config.conf.manualActivateProfile(None)\n" + names) == [None, None]
	session.press("control")
	session.quiet(session.mark(), 0.5)
	assert inside(session, names) == [None] and inside(session, title) == usual
	session.end()


def test_soundsForItems(start, tmp_path):
	session = start(replace={"synth =": "synth = espeak"})
	button, only, focus = tone(tmp_path / "button.wav", 500), tone(tmp_path / "check box.wav", 900), tone(tmp_path / "focus.wav", 300)
	scheme(session, {
		"role.BUTTON": {"sound": button, "soundOnly": False},
		"role.CHECKBOX": {"sound": only, "soundOnly": True},
		"nvdaSound.focusMode": {"sound": focus, "soundOnly": False},
	})
	sounds = session.settings / "ClassicSpeech" / "Schemes" / "Default" / "Sounds"
	print("  scheme.json:", (sounds.parent / "scheme.json").read_text(encoding="utf-8"))
	assert sorted(path.name for path in sounds.iterdir()) == ["button.wav", "check box.wav", "focus.wav"]
	mark = session.mark()
	session.press("Tab")
	print("  the check box:", session.quiet(mark, 0.8), session.records(mark))
	assert "check box" not in plain(" ".join(session.speech(mark)))
	assert [Path(path).name for path in session.soundFiles(mark)] == ["check box.wav"], session.records(mark)
	mark = session.mark()
	session.press("shift+Tab")
	print("  the button:", session.quiet(mark, 0.8), session.records(mark))
	assert "press me button" in plain(" ".join(session.speech(mark)))
	assert [Path(path).name for path in session.soundFiles(mark)] == ["button.wav"], session.records(mark)
	inside(session, "import browseMode, nvwave\nnvwave.playWaveFile(browseMode.__file__ and __import__('applicationResources').dataPath('waves') + '/focusMode.wav')")
	time.sleep(0.5)
	print("  the sound of Linda's own:", session.soundFiles())
	assert any(path.endswith("Sounds/focus.wav") for path in session.soundFiles()), session.soundFiles()
	session.end()


def test_schemesOnAPage(start, tmp_path):
	session = start(replace={"synth =": "synth = espeak"})
	scheme(session, {
		"role.LINK": {"sound": tone(tmp_path / "link.wav", 700), "soundOnly": True},
		"role.HEADING.2": {"voice": {"enabled": True, "engine": "", "bySynth": {"espeak": {"baseline": {}, "overrides": {"pitch": 90}}}}},
	})
	startFirefox(session.desktop, PAGE)
	session.quiet(session.mark(), 2.0)
	press(session, "control+Home")
	for key in ("k", "h", "h", "Down", "Down"):
		mark = session.mark()
		session.press(key)
		print(f"  {key}: {session.quiet(mark, 0.8)}", [(one["parts"], one["pitch"]) for one in session.records(mark) if one["kind"] == "speech"])
	session.end()


def test_messagesWithPriority(start):
	"""A message of ClassicSpeech in the middle of long speech, without and with priority over Linda's."""
	session = start(replace={"synth =": "synth = espeak"})
	for priority in (False, True):
		inside(session, f"config.conf['classicSpeech']['prioritizeMessages'] = {priority}")
		mark = session.mark()
		inside(session, """
import ui
for number in range(1, 5):
	ui.message(f"Text number {number} is long enough to take a while until it has been read to its end.")
""")
		time.sleep(1)
		inside(session, "from globalPlugins._speech_core.message_priority import speak_message\nspeak_message('The page is here')")
		session.heard(*(("The page is here", "number 4") if priority else ("number 4", "The page is here")), since=mark, timeout=60)
		said = session.quiet(mark, 1.5)
		print(f"  priority {priority}:", *said, sep="\n    ")
		assert not priority or "the page is here" in plain(" ".join(said[:2])), said
		# Linda stops speech by herself, as when another window comes. With priority the message is said to its end first.
		mark = session.mark()
		inside(session, """
import speech, ui
from globalPlugins._speech_core.message_priority import speak_message
speak_message("Garden page. Two buttons, two landmarks, four form fields, three headings, three links and one table.")
speech.cancelSpeech()
ui.message("Afterwards")
""")
		session.heard("Afterwards", since=mark, timeout=60)
		times = {
			word: one["t"] for one in session.records(mark) if one["kind"] == "speech"
			for word in " ".join(part for part in one["parts"] if isinstance(part, str)).split()[:1]}
		waited = times["Afterwards"] - times.get("Garden", times["Afterwards"])
		print(f"    stopped by Linda: the next words came {waited:.1f} s after the message began")
		assert (waited > 2) == priority, times
	session.end()


def test_previews(start, tmp_path):
	"""The buttons that let a person hear a voice or a sound in the settings."""
	session = start(replace={"synth =": "synth = espeak"})
	scheme(session, {"role.BUTTON": {
		"sound": tone(tmp_path / "bell.wav", 500), "soundOnly": False,
		"voice": {"enabled": True, "engine": "", "bySynth": {"espeak": {"baseline": {}, "overrides": {"pitch": 90}}}}}})
	inside(session, """
one = store.SchemeStore()
usual = one.active_scheme
one.add_scheme("Quiet")
one.set_active_scheme(usual)
one.apply()
one.mark_applied()
""")
	choose(session, "Preferences", "ClassicSpeech", "Voice Profiles")
	tab_to(session, "Preview selected profile")
	said = press(session, "space", until="This is a preview of the selected")
	print("  a voice profile:", said)
	press(session, "Escape")
	choose(session, "Preferences", "ClassicSpeech", "Speech and Sound Schemes")
	assert change(session, "Active scheme:") == "Quiet"
	assert new_choice(session, "Up") == "Default"
	change(session, "List:")
	tab_to(session, "Scheme items")
	assert plain(control(session)["name"]).startswith("button"), control(session)
	tab_to(session, "Play sound")
	mark = session.mark()
	press(session, "space", wait=1.0)
	print("  Play sound:", session.soundFiles(mark))
	assert any(path.endswith("bell.wav") for path in session.soundFiles(mark)), session.records(mark)
	change(session, "When playing the sound:")
	tab_to(session, "Speak a voice preview")
	mark = session.mark()
	press(session, "space", wait=2.0, patience=5)
	spoken = [one for one in session.records(mark) if one["kind"] == "speech"]
	print("  Speak a voice preview:", [(one["parts"], one["pitch"]) for one in spoken])
	assert any(one["pitch"] == 90 or {"pitch": 90} in one["parts"] for one in spoken), spoken
	# The first step down asks for the other synthesizers, and the list then begins with the active one again.
	tab_to(session, "Synthesizer:")
	said = press(session, "Down", wait=1.5, patience=5.0)
	print("  Synthesizer:", said, control(session)["value"])
	assert "other synthesizers" in plain(" ".join(said)), said
	for words in ("Synthesizer:", "Voice:"):
		change(session, words)
	all_have_room(session)
	press(session, "Escape", wait=1.0)
	# The commands that come without a key, with one given to them as Linda's Input Gestures window does it.
	inside(session, """
import inputCore
for key, name in (("f7", "toggleSpeechSchemes"), ("f8", "nextSpeechScheme")):
	inputCore.manager.userGestureMap.add("kb:NVDA+control+" + key, "globalPlugins.classicSpeech", "GlobalPlugin", name)
""")
	for key, words in (("F7", "Speech and sound schemes off"), ("F7", "Speech and sound schemes on"), ("F8", "Scheme Quiet"), ("F8", "Scheme Default")):
		said = press(session, f"{session.key}+control+{key}", until=words)
		print(f"  a key for a command: {said}")
		assert plain(words) in plain(" ".join(said)), said
	session.end(allowed=NAMELESS_STATES)


@pytest.mark.parametrize("name", ["General Settings", "Web / Browse Mode Settings", "Voice Profiles"])
def test_everyListSaysItsNewChoice(start, name):
	session = start(replace={"synth =": "synth = espeak"})
	choose(session, "Preferences", "ClassicSpeech", name)
	walked = pages(session, name, lists)
	assert any(walked.values()), walked
	press(session, "Escape")
	session.end(allowed=NAMELESS_STATES)


def test_exportAndImport(start, tmp_path):
	session = start(replace={"synth =": "synth = espeak"})
	scheme(session, {"role.BUTTON": {"sound": tone(tmp_path / "bell.wav", 500), "soundOnly": False}})
	package, voices = tmp_path / "Garden.classicspeech-scheme", tmp_path / "Mine.classicspeech-voices"
	choose(session, "Preferences", "ClassicSpeech", "Speech and Sound Schemes")

	def file(path):
		time.sleep(1)
		session.press("control+a")
		session.desktop.typeText(str(path))
		time.sleep(0.5)
		return press(session, "Return", wait=1.0, until="Information")

	def closed(words):
		"""The message is closed, and the focus is where ClassicSpeech puts it, and is said."""
		print("  closed:", press(session, "Return", wait=0.8, until=words))
		here = control(session)
		assert plain(here["name"]).startswith(plain(words)), here
	tab_to(session, "Export scheme")
	print("  export:", press(session, "space", wait=1.0))
	print("  saved:", file(package))
	assert package.exists()
	closed("Export scheme")
	tab_to(session, "Import scheme")
	print("  import:", press(session, "space", wait=1.0))
	print("  read:", file(package))
	closed("Active scheme")
	tab_to(session, "OK")
	print("  OK:", press(session, "Return", wait=1.0))
	folders = sorted(path.name for path in (session.settings / "ClassicSpeech" / "Schemes").iterdir())
	assert folders == ["Default", "Default 2"], folders
	assert (session.settings / "ClassicSpeech" / "Schemes" / "Default 2" / "Sounds" / "bell.wav").exists()
	choose(session, "Preferences", "ClassicSpeech", "Voice Profiles")
	tab_to(session, "Export voice profiles")
	print("  export:", press(session, "space", wait=1.0))
	print("  saved:", file(voices))
	closed("Export voice profiles")
	assert json.loads(voices.read_text(encoding="utf-8"))["format"] == "ClassicSpeech voice profiles"
	tab_to(session, "Import voice profiles")
	print("  import:", press(session, "space", wait=1.0))
	print("  read:", file(voices))
	closed("Import voice profiles")
	press(session, "Escape")
	session.end(allowed=NAMELESS_STATES)


# Updates, reset and removal

def test_theUpdateOffer(start):
	session = start()
	session.begin("""
import wx
from globalPlugins._speech_core import update_check
release = update_check.Release(
	version="9.9", name="ClassicSpeech 9.9", notes="## What's new\\n\\n* A first thing.\\n* A second thing.", page_url="https://example.invalid/",
	addon_name="ClassicSpeech-9.9.nvda-addon", addon_url="https://example.invalid/ClassicSpeech-9.9.nvda-addon", addon_size=100)
wx.CallAfter(update_check.UpdateChecker()._offer, release, "1.18", "joshknnd1982/classicspeech-nvda")
""")
	mark = 0
	session.heard("ClassicSpeech update", since=mark)
	print("  the offer:", *session.quiet(mark, 1.0), sep="\n    ")
	text = plain(" ".join(session.speech(mark)))
	assert "comes as a new package" in text and "you have version 1.18" in text, text
	print("  Down:", press(session, "Down"), press(session, "Down"))
	stops = walk(session)
	assert [one["name"] for one in stops][0] == "Close" and len(stops) == 2, stops
	press(session, "Escape")
	session.end()


def changed(session):
	"""Settings of ClassicSpeech's own, and of Linda's that go with them."""
	inside(session, """
from globalPlugins._speech_core.nvda_settings_backup import set_nvda_setting
set_nvda_setting(("presentation",), "reportTooltips", True)
set_nvda_setting(("documentFormatting",), "reportLinks", False)
profile_config._set_active_profile_name("Advanced")
profile_config._apply_profile_live("Advanced")
config.conf.save()
""")
	assert (session.settings / "ClassicSpeech" / "settings.ini").exists()
	backup = json.loads((session.settings / "ClassicSpeech" / "nvda-settings-backup.json").read_text(encoding="utf-8"))
	print("  backup:", json.dumps(backup)[:600])


def test_reset(start):
	session = start()
	changed(session)
	assert session.conf("documentFormatting", "reportLinks") is False
	said = choose(session, "Preferences", "ClassicSpeech", "Reset All ClassicSpeech Settings")
	assert "do you really want to reset" in plain(" ".join(said)), said
	print("  Linda+E:", press(session, session.key + "+e", wait=0.8))
	said = press(session, "alt+y", wait=1.5)
	print("  Yes:", said)
	assert "settings were reset" in plain(" ".join(said)), said
	press(session, "Return", wait=0.8)
	assert session.conf("documentFormatting", "reportLinks") is True
	assert inside(session, "result = config.conf['classicSpeech']['defaultProfile']") == "Beginner"
	session.end()


def test_removalPutsEverythingBack(start):
	session = start()
	changed(session)
	session.end()
	folder = session.settings
	assert "reportLinks = False" in (folder / "nvda.ini").read_text(encoding="utf-8")
	(folder / "addonsState.json").write_text(json.dumps({"pendingRemovesSet": ["ClassicSpeech"]}), encoding="utf-8")
	again = start(session, app=False)
	print("  log:", *[line for line in again.log.splitlines() if "ClassicSpeech" in line], sep="\n    ")
	assert not (again.settings / "addons" / "ClassicSpeech").exists()
	assert not (again.settings / "ClassicSpeech").exists()
	assert again.conf("documentFormatting", "reportLinks") is True
	assert again.conf("presentation", "reportTooltips") is False
	ini = (again.settings / "nvda.ini").read_text(encoding="utf-8")
	assert "reportLinks = False" not in ini and "classicSpeech" not in ini, ini
	again.end()


# What only Linux has

def test_edgeNotifications(start):
	session = start()
	edge = session.desktop.startApp([sys.executable, str(PROGRAMS / "msedge.py")], title="Edge stand-in")
	desktopSession.activate("Edge stand-in")
	session.quiet(session.mark(), 1.0)
	facts = inside(session, "import api\napp = api.getFocusObject().appModule\nresult = [app.appName, type(app).__module__]")
	print("  app module:", facts)
	assert facts == ["msedge", "appModules.msedge"]

	def words(text):
		mark = session.mark()
		edge.stdin.write(text + "\n")
		edge.stdin.flush()
		time.sleep(0.5)
		return plain(" ".join(session.quiet(mark, 0.8)))
	heard = {text: words(text) for text in ("Loading page", "Download finished", "say Loading page", "say Tab closed")}
	print("  by default:", heard)
	assert not heard["Loading page"] and not heard["say Loading page"], heard
	assert "download finished" in heard["Download finished"] and "tab closed" in heard["say Tab closed"], heard
	inside(session, """
from globalPlugins._speech_core.settings import edge_notifications_config as edge
for _time in range(2):
	edge.set_enabled_activity_ids(["PageLoading"])
	edge.set_custom_messages({"PageLoading": "Edge is loading"})
""")
	heard = {text: words(text) for text in ("Loading page", "Loading complete", "say Loading page")}
	print("  announced, with own words:", heard)
	assert "edge is loading" in heard["Loading page"] and "edge is loading" in heard["say Loading page"], heard
	session.end()


def test_filesInCaja(start, tmp_path):
	session = start()
	folder = tmp_path / "docs"
	folder.mkdir()
	for name in ("apple.txt", "banana.txt", "cherry.txt"):
		(folder / name).write_text("text")
	session.desktop.startApp(["caja", "--no-desktop", str(folder)], title="docs", timeout=60)
	mark = session.mark()
	desktopSession.activate("docs")
	print("  Caja:", session.quiet(mark, 1.5))
	print("  Down:", press(session, "Down"), press(session, "Right"))
	moved = press(session, "control+End", wait=1.0)
	print("  Control+End:", moved)
	assert "not selected" in plain(" ".join(moved)) and "cherry" in plain(" ".join(moved)), moved
	on = press(session, "control+space", wait=1.0, patience=3.0)
	off = press(session, "control+space", wait=1.0, patience=3.0)
	print("  Control+Space:", on, off)
	assert plain(" ".join(on)) == "selected" and plain(" ".join(off)).startswith("not selected"), (on, off)
	inside(session, "plugin._unregister_speech_hook()")
	print("  without ClassicSpeech:", press(session, "control+space", wait=0.8), press(session, "control+space", wait=0.8))
	facts = inside(session, "import api\nresult = [linda.window_classes(api.getFocusObject()), linda.is_file_manager(api.getFocusObject())]")
	print("  window classes:", facts)
	assert facts[1], facts
	session.end()


def test_inSpanish(start):
	session = start(replace={"language =": "language = es"})
	said = press(session, session.key + "+n", wait=0.8)
	print("  menu:", said)
	said = press(session, "Return", wait=0.8)
	for _count in range(25):
		if "classicspeech" in plain(" ".join(said)):
			break
		said = press(session, "Down")
	said = press(session, "Return", wait=0.8)
	print("  ClassicSpeech:", said, *[press(session, "Down") for _count in range(5)])
	assert "configuración general" in plain(" ".join(said)) or "opciones generales" in plain(" ".join(said)), said
	press(session, "Escape", "Escape", "Escape", "Escape")
	words = inside(session, "from globalPlugins._speech_core.localization import _\nresult = [_(linda.UPDATE_BY_PACKAGE), _('Use Windows locale for date format')]")
	print("  words:", words)
	assert words[0].startswith("En Linux") and words[1] == "Usar la configuración de idioma del equipo para el formato de fecha", words
	session.end()

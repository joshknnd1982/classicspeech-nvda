"""What ClassicSpeech asks of Linux when it runs in Linda.

Linda (https://github.com/getlinda/linda) is NVDA's own code brought to Linux, so
nearly all of ClassicSpeech runs in it as it is. The few places that ask Windows
something, such as a window handle, a dialog's default button or the date format,
ask this module instead when ``ACTIVE`` is true. In NVDA on Windows, and in the
harnesses, ``ACTIVE`` is false and nothing in here is used.

Linda's own modules are asked for by name while running, in ``_module``: NVDA has
none of them, and tests/classic_speech_runtime_imports_harness.py rightly refuses
imports of modules NVDA doesn't ship.
"""
from __future__ import annotations

import contextlib
import ctypes
import datetime
import functools
import importlib
import importlib.util
import re
import sys
import threading


def _runs_in_linda() -> bool:
	if sys.platform != "linux":
		return False
	try:
		return importlib.util.find_spec("linuxPlatform") is not None
	except (ImportError, ValueError):
		return False


#: True when ClassicSpeech runs in Linda, the screen reader for Linux.
ACTIVE = _runs_in_linda()


def _module(name):
	return importlib.import_module(name)


def _log():
	import logHandler

	return logHandler.log


# -- words --------------------------------------------------------------------------


def _(message):
	"""Mark words for scripts/update_translations.py; localization.py translates them."""
	return message


#: ClassicSpeech's words that name something only Windows has, as they are true on Linux.
WORDING = {
	"Use Windows locale for date format": _("Use the computer's language settings for date format"),
	(
		"NVDA native is the safe default and leaves numbers unchanged for NVDA and the active synthesizer. "
		"Threshold digit spelling only rewrites standalone integer strings at the selected length or longer. "
		"Phone number processing handles common U.S.-style phone numbers as grouped digits when enabled. "
		"Friendly toll-free prefixes say numbers like 1-800 as one eight hundred. "
		"Currency processing can say simple dollar amounts as dollars and cents for synths that do not. "
		"Ordinal processing can say standalone tokens such as 1st and 22nd as words. "
		"ISO year-first recognition handles strict four-digit year-first dates such as 2026-09-05 without changing the selected numeric date format. "
		"When Windows locale is enabled, unsupported Windows date formats fall back to the selected numeric date format. "
		"Currency, times, non-phone codes, and alphanumeric strings are left unchanged."
	): _(
		"NVDA native is the safe default and leaves numbers unchanged for NVDA and the active synthesizer. "
		"Threshold digit spelling only rewrites standalone integer strings at the selected length or longer. "
		"Phone number processing handles common U.S.-style phone numbers as grouped digits when enabled. "
		"Friendly toll-free prefixes say numbers like 1-800 as one eight hundred. "
		"Currency processing can say simple dollar amounts as dollars and cents for synths that do not. "
		"Ordinal processing can say standalone tokens such as 1st and 22nd as words. "
		"ISO year-first recognition handles strict four-digit year-first dates such as 2026-09-05 without changing the selected numeric date format. "
		"When the computer's language settings are used, date formats ClassicSpeech doesn't know fall back to the selected numeric date format. "
		"Currency, times, non-phone codes, and alphanumeric strings are left unchanged."
	),
}

#: What the update offer says instead of asking to install: here ClassicSpeech comes as a package.
UPDATE_BY_PACKAGE = _(
	"On Linux a new version of ClassicSpeech comes as a new package. Update the package the way you installed it. "
	"Then start Add ClassicSpeech to Linda from the menu, and restart Linda. Your ClassicSpeech settings are kept."
)

# The same whole word Linda looks for in NVDA's own messages.
_NVDA = re.compile(r"(?<![A-Za-z0-9_])NVDA(?![A-Za-z0-9_])")


def linux_wording(message):
	"""The words to look up a translation for: those that are true on Linux where they differ."""
	return WORDING.get(message, message) if ACTIVE else message


def named(text):
	"""``text`` with Linda's name where it names NVDA, as Linda does with NVDA's own messages."""
	return _NVDA.sub("Linda", text) if ACTIVE and "NVDA" in text else text


# -- the desktop ----------------------------------------------------------------------


def open_with_desktop(path):
	"""Open a file or folder with the program the desktop has for it, without waiting for it."""
	_module("linuxPlatform.files").startfile(path)


def short_date_pattern():
	"""The date order of the user's language settings, written as a Windows short date pattern."""
	try:
		written = _module("linuxPlatform.posixLocale").formatDate(None, datetime.datetime(2033, 11, 22), None, False)
	except Exception:
		_log().debug("ClassicSpeech: failed reading the date format", exc_info=True)
		return None
	return written.replace("2033", "yyyy").replace("33", "yy").replace("11", "MM").replace("22", "dd")


def waves_folder():
	"""The folder of Linda's own sounds, which holds the files NVDA's waves folder does."""
	try:
		return _module("applicationResources").dataPath("waves")
	except Exception:
		return None


# -- windows and objects ---------------------------------------------------------------


def _node(obj):
	"""The object's place in its program, on the accessibility bus, or None."""
	try:
		return getattr(obj, "node", None)
	except Exception:
		return None


def _client():
	return _module("linuxPlatform.atspi.handler").client()


def window_handle(obj):
	"""What tells one control from another: its window handle on Windows, its accessible object here.

	Windows gives each control a number of its own. AT-SPI gives each accessible object
	a program and a path, which serve for the same comparisons.
	"""
	if ACTIVE:
		node = _node(obj)
		return node.key if node is not None else None
	return getattr(obj, "windowHandle", None)


def window_key(obj):
	"""What tells the top-level window that holds ``obj`` from others, or None."""
	node = _node(obj)
	if node is None:
		return None
	try:
		window = _client().topLevel(node)
	except Exception:
		return None
	return window.key if window is not None else None


def wx_window_of(obj):
	"""Linda's own wx window that holds ``obj``, or None, as for a message box of GTK's.

	wx loses track of the focus here once a menu or a choice's list has been open, so the
	window is found by the name it has on the accessibility bus.
	"""
	import wx

	node = _node(obj)
	if node is None:
		return None
	client = _client()
	window = client.topLevel(node)
	if window is None:
		return None
	title = client.name(window)
	shown = [one for one in wx.GetTopLevelWindows() if one.IsShown() and one.GetTitle() == title]
	return next((one for one in shown if one.IsActive()), shown[0] if shown else None)


def is_focused_wx_window(window) -> bool:
	"""True while the keyboard is in ``window``, one of ClassicSpeech's own controls."""
	import wx

	try:
		return bool(window) and wx.Window.FindFocus() is window
	except Exception:
		return False


def has_moved_on(control, *remade) -> bool:
	"""True when the keyboard has left ``control`` meanwhile, and not for a control in the ``remade`` panels.

	What once_read does comes a moment after the choice. It must not take the focus back then.
	"""
	if not ACTIVE:
		return False
	try:
		window = _module("linuxPlatform.ownGui")._focusAndItsParent()[0]
	except Exception:
		return False
	if window is None:
		return False
	while window is not None:
		if window is control or window in remade:
			return False
		window = window.GetParent()
	return True


def _app_name(obj) -> str:
	try:
		return str(getattr(getattr(obj, "appModule", None), "appName", "") or "")
	except Exception:
		return ""


#: The names Linda gives the file managers of the Linux desktops.
_FILE_MANAGERS = frozenset({
	"caja", "nautilus", "nemo", "thunar", "dolphin", "pcmanfm", "pcmanfm-qt", "io.elementary.files",
})


def is_file_manager(obj) -> bool:
	"""Whether ``obj`` belongs to the desktop's file manager, File Explorer's counterpart."""
	return _app_name(obj).lower() in _FILE_MANAGERS


def window_classes(obj):
	"""The names a program's window goes by, the counterpart of a window class on Windows.

	The desktop knows a window by its program's class, such as ``firefox`` or ``Caja``. In a
	Wayland session, and for a window that isn't in front, only the program's name is known.
	"""
	names = []
	try:
		if not _module("linuxPlatform.displayServer").isWayland():
			windows = _module("linuxPlatform.x11Windows")
			window = windows.activeWindow()
			if window and obj.processID in (windows.processID(window), windows.clientProcessID(window)):
				names.extend(reversed(windows.windowClass(window)))
	except Exception:
		_log().debug("ClassicSpeech: reading the window's class failed", exc_info=True)
	names.append(_app_name(obj))
	return [name for index, name in enumerate(names) if name and name not in names[:index]]


# -- a dialog's default button --------------------------------------------------------------

_DEFAULT_STATE = "is-default"
#: Default buttons looked at in one dialog; there is one, seldom a second in a part of its own.
_DEFAULT_BUTTONS_LIMIT = 5


def _toolkit(obj) -> str:
	try:
		return str(getattr(obj, "toolkit", "") or "")
	except Exception:
		return ""


def has_default_state(obj) -> bool:
	try:
		return _DEFAULT_STATE in obj.atspiStates
	except Exception:
		return False


def default_state_follows_focus(obj) -> bool:
	"""Whether a focused button takes the default state from the dialog's own default button.

	GTK 3, which wx uses too, and Qt do that, as Windows does. Web browsers keep it on a
	form's first submit button.
	"""
	return _toolkit(obj) in ("gtk", "Qt")


def objects_in_default_state(container):
	"""The objects in ``container`` that say they are the default, asked of the program at once."""
	node = _node(container)
	if node is None:
		return []
	try:
		found = _client().matchesWithState(node, _DEFAULT_STATE, _DEFAULT_BUTTONS_LIMIT)
		get = _module("linuxPlatform.atspi.handler").getObject
		return [get(match) for match in found]
	except Exception:
		_log().debugWarning("ClassicSpeech: looking for a default button failed", exc_info=True)
		return []


def is_showing(obj) -> bool:
	"""Whether a button seen earlier is still there to be pressed."""
	try:
		return {"showing", "sensitive"} <= obj.atspiStates
	except Exception:
		return False


def is_form(obj) -> bool:
	"""Whether ``obj`` is a web page's form."""
	try:
		return str(obj.atspiAttributes.get("tag", "")).lower() == "form"
	except Exception:
		return False


# -- pictures of buttons ----------------------------------------------------------------------


#: Seconds NVDA+E waits at most for the desktop's picture of a window.
_PICTURE_SECONDS = 3


def _kwin_picture():
	"""KDE's picture of the window in front, with what KWin says of it, taken off the main thread."""
	import api

	kwin = _module("linuxPlatform.kwinScreenshot")
	foreground = api.getForegroundObject()
	bounds, caption, process = tuple(foreground.location), foreground.name, foreground.processID
	taken = []

	def take():
		with contextlib.suppress(Exception):
			taken.append(kwin.captureActiveWindow(includeDecoration=False, withMetadata=True))

	thread = threading.Thread(target=take, name="ClassicSpeechPicture", daemon=True)
	thread.start()
	thread.join(_PICTURE_SECONDS)
	if not taken:
		raise RuntimeError("KWin gave no picture of the window")
	image, metadata, info = taken[0]
	kwin.validateWindowIdentity(metadata, info, bounds, process, caption)
	return image, metadata, bounds


def screen_capture():
	"""A function that gives the pixels of a rectangle as rows of ``(red, green, blue)``.

	An X session lets every program read the screen. In a Wayland session only KDE has a way
	that asks nobody, a picture of the window in front, of which the rectangles are parts.
	"""
	if not _module("linuxPlatform.displayServer").isWayland():
		def from_screen(left, top, width, height, sample_width, sample_height):
			bitmap = _module("linuxPlatform.screenBitmap").ScreenBitmap(sample_width, sample_height)
			pixels = bitmap.captureImage(left, top, width, height)
			return [[(pixel.rgbRed, pixel.rgbGreen, pixel.rgbBlue) for pixel in row] for row in pixels]

		return from_screen
	if _module("linuxPlatform.displayServer").compositor() != "kde":
		raise RuntimeError("this desktop lets no program see the screen without asking")
	image, metadata, bounds = _kwin_picture()

	def from_picture(left, top, width, height, sample_width, sample_height):
		part = _module("linuxPlatform.kwinScreenshot").cropObject(image, metadata, bounds, (left, top, width, height))
		part = part.Scale(sample_width, sample_height)
		data = bytes(part.GetData())
		row_length = sample_width * 3
		return [
			[tuple(data[start : start + 3]) for start in range(row, row + row_length, 3)]
			for row in range(0, row_length * sample_height, row_length)
		]

	return from_picture


def _shadow_of(window):
	"""The width of the shadow a program draws around its own window: left, right, top and bottom."""
	windows = _module("linuxPlatform.x11Windows")
	with windows._lock:
		connection = windows._connection()
		extents = windows._window(connection, window).get_full_property(
			connection.intern_atom("_GTK_FRAME_EXTENTS"), _module("Xlib.Xatom").CARDINAL)
	return tuple(extents.value) if extents is not None and len(extents.value) == 4 else (0, 0, 0, 0)


def place_on_screen(obj):
	"""The left, top, width and height of ``obj``, or None.

	A program made with GTK 4 knows only where it is in its window, so in an X session the
	window's own place is added. In a Wayland session all places are in the window.
	"""
	node = _node(obj)
	if node is None or _module("linuxPlatform.displayServer").isWayland() or _client().toolkit(node) != "GTK":
		return obj.location
	place = _client().windowExtents(node)
	windows = _module("linuxPlatform.x11Windows")
	window = windows.activeWindow()
	origin = windows.location(window) if window else None
	if place is None or origin is None:
		return None
	left, _right, top, _bottom = _shadow_of(window)
	return origin[0] + left + place[0], origin[1] + top + place[1], place[2], place[3]


def pointer_position():
	"""Where the mouse pointer is, or None."""
	try:
		return _module("linuxPlatform.pointer").position()
	except Exception:
		return None


# -- ClassicSpeech's own windows -----------------------------------------------------------------

#: The names wx gives controls nobody named.
_WX_NAMES = frozenset({
	"", "choice", "comboBox", "labelStr", "listBox", "listCtrl", "slider", "spinCtrl", "text", "treeCtrl", "wxSpinCtrl",
})


def _plain(label) -> str:
	return str(label or "").replace("&", "").strip().rstrip(":").strip()


def _atk():
	"""The calls of ATK, GTK's side of the accessibility bus, that Linda has no use for herself."""
	atk = ctypes.CDLL("libatk-1.0.so.0")
	atk.atk_object_set_description.argtypes = (ctypes.c_void_p, ctypes.c_char_p)
	atk.atk_object_set_description.restype = None
	atk.atk_object_remove_relationship.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p)
	return atk


def _accessible_of(gtk, widget):
	return gtk._functions["gtk_widget_get_accessible"](widget)


def _part_from_panels(gtk, atk, texts, panels):
	"""Take away a text's place as the name of the panel after it, which wx on Linux gives it.

	The whole text would be spoken each time the focus comes into the panel. On Windows it is not.
	"""
	for label in texts:
		panel = gtk.mnemonicWidget(label)
		if panel in panels:
			gtk.setMnemonicWidget(label, None)
			atk.atk_object_remove_relationship(_accessible_of(gtk, panel), gtk._labelledBy, _accessible_of(gtk, label))


def name_controls(window):
	"""Give the controls in one of ClassicSpeech's windows their names for screen readers.

	ClassicSpeech names its controls with ``SetName``, which wx keeps to itself on Linux, and
	with the text before them, which wx on Linux hands to the box around a list or a field.
	Linda repairs both for NVDA's settings dialogs only, so this asks it to do the same here.
	"""
	if not ACTIVE:
		return
	import wx

	named_kinds = (
		wx.TextCtrl, wx.ListBox, wx.ListCtrl, wx.TreeCtrl, wx.Slider, wx.SpinCtrl, wx.Choice, wx.ComboBox,
	)

	def name_now():
		if not window or window.IsBeingDeleted():
			return
		try:
			own_gui = _module("linuxPlatform.ownGui")
			gtk = own_gui._gtkCalls()
			texts, labels, panels = {}, [], set()
			controls = []
			pending = list(window.GetChildren())
			while pending:
				control = pending.pop()
				pending.extend(control.GetChildren())
				if isinstance(control, wx.StaticText):
					texts.setdefault(_plain(control.GetLabel()), control)
					if gtk.isLabel(own_gui._widget(control)):
						labels.append(own_gui._widget(control))
				elif isinstance(control, (wx.Panel, wx.ScrolledWindow)):
					panels.add(own_gui._widget(control))
				elif isinstance(control, named_kinds) and control.GetName() not in _WX_NAMES:
					controls.append(control)
			_part_from_panels(gtk, _atk(), labels, panels)
			own_gui._repairLabels(window)
			for control in controls:
				name = _plain(control.GetName())
				if name in texts:
					own_gui._labelControl(texts[name], control)
				if name not in texts or isinstance(control.GetParent(), wx.StaticBox):
					# In a group box Linda takes a read-only field for its only one, and names it after the box.
					# GTK names the last two kinds by their choice, which Linda reads as their value.
					if not isinstance(control, (wx.Choice, wx.ComboBox)):
						gtk.setAccessibleName(gtk.control(own_gui._widget(control)), name)
		except Exception:
			_log().debugWarning("ClassicSpeech: naming the controls of a window failed", exc_info=True)

	def once_idle(event):
		event.Skip()
		window.Unbind(wx.EVT_IDLE, handler=once_idle)
		wx.CallAfter(name_now)

	name_now()
	# wx pairs texts and controls once more as GTK first shows them, after this returns, and
	# again when it is next idle.
	wx.CallAfter(name_now)
	window.Bind(wx.EVT_IDLE, once_idle)


def describe_panel(panel, title, description):
	"""Give a settings page its name and what it is for, spoken when the focus comes into it."""
	try:
		own_gui = _module("linuxPlatform.ownGui")
		gtk = own_gui._gtkCalls()
		widget = own_gui._widget(panel)
		gtk.setAccessibleName(widget, title)
		_atk().atk_object_set_description(_accessible_of(gtk, widget), description.encode())
	except Exception:
		_log().debugWarning("ClassicSpeech: describing a settings page failed", exc_info=True)


def fit_contents(panel):
	"""Show a panel whose controls have changed only while it has some, and give them their room.

	wx on Linux stops at an empty panel with Tab, and GTK's sliders are too high for the room there was.
	"""
	if not ACTIVE:
		return
	import wx

	def make_room():
		window = panel
		while window and not window.IsTopLevel():
			window.InvalidateBestSize()
			if isinstance(window, wx.ScrolledWindow):
				window.FitInside()
				window.Layout()
				return
			window = window.GetParent()

	panel.Show(bool(panel.GetChildren()))
	wx.CallAfter(make_room)


#: What once_read has still to do: the timers and what they start, by the method's name.
_waiting = {}


def once_read(work, *args):
	"""Do ``work``, a method that brings a window up to date after a new choice in one of its lists.

	Of what a program tells within one pass, Linda keeps the ten newest events and those of the
	focus. The focus in GTK's list is the button inside it, so the list's own event, by which she
	learns of the new choice, counts among the ten. Many other controls that change at once push it
	out, and nothing is said. So on Linux they change a moment later. The choice itself is not for
	this: it must be stored before.
	"""
	if not ACTIVE:
		work(*args)
		return
	import wx

	name = work.__qualname__

	def do():
		_waiting.pop(name, None)
		if work.__self__:
			work(*args)

	if name in _waiting:
		_waiting[name][0].Stop()
	_waiting[name] = wx.CallLater(300, do), do


def finish_waiting():
	"""Do at once what still waits, before a window saves its settings or shows something else."""
	while _waiting:
		timer, do = next(iter(_waiting.values()))
		timer.Stop()
		do()


@functools.cache
def _choice_for_combo_box():
	import wx

	class ChoiceForComboBox(wx.Choice):
		"""A list to choose from that is asked and told as a read-only wx.ComboBox is."""

		def GetValue(self):
			return self.GetStringSelection()

		def SetValue(self, value):
			self.SetStringSelection(value)

		def Bind(self, event, handler, *args, **kwargs):
			super().Bind(wx.EVT_CHOICE if event is wx.EVT_COMBOBOX else event, handler, *args, **kwargs)

	return ChoiceForComboBox


def ComboBox(parent, *, choices, style):
	"""A read-only combo box. GTK's has a text field and a button, each with a Tab stop of its own, so Linux gets a choice."""
	import wx

	if ACTIVE:
		return _choice_for_combo_box()(parent, choices=choices)
	return wx.ComboBox(parent, choices=choices, style=style)


# -- what the System voice speaks ------------------------------------------------------------------

#: The desktop's notifications, the counterpart of Windows' toasts: classes in NVDAObjects.AtSpi and events.
NOTIFICATION_EVENTS = (
	("DesktopNotification", "event_alert"),
	("DesktopNotification", "event_show"),
)


def route_system_messages(routing):
	"""Speak what Linda says of the session itself in ``routing()``, a context for the System voice.

	They are the messages that the screen was locked and unlocked, the counterpart of Windows'
	secure desktop. Returns a function that undoes it.
	"""
	undo = []
	try:
		tracking = _module("winAPI.sessionTracking")
		announce = tracking._announce

		@functools.wraps(announce)
		def announced(*args, **kwargs):
			import queueHandler
			import ui

			# The message is queued, so the route has to go with it.
			original_message = ui.message

			def message(*message_args, **message_kwargs):
				with routing():
					return original_message(*message_args, **message_kwargs)

			original_queue = queueHandler.queueFunction

			def queue(event_queue, function, *queue_args, **queue_kwargs):
				if function is original_message:
					function = message
				return original_queue(event_queue, function, *queue_args, **queue_kwargs)

			queueHandler.queueFunction = queue
			try:
				return announce(*args, **kwargs)
			finally:
				queueHandler.queueFunction = original_queue

		tracking._announce = announced
		undo.append((tracking, "_announce", announced, announce))
	except Exception:
		_log().debug("ClassicSpeech: Linda's lock messages keep their voice", exc_info=True)

	def restore():
		for module, name, wrapper, original in reversed(undo):
			with contextlib.suppress(Exception):
				if getattr(module, name, None) is wrapper:
					setattr(module, name, original)

	return restore


# -- web pages ---------------------------------------------------------------------------------------


def route_loaded_pages(handle):
	"""Call ``handle(document)`` when a page in a browser has been loaded.

	A global plugin gets NVDA's event for this on Windows. Here Linda's own document learns it
	from the browser and passes it to nobody. Returns a function that undoes it.
	"""
	try:
		buffer_class = _module("virtualBuffers.atspi").AtSpiBuffer
		read, completed = buffer_class._loadBufferDone, buffer_class.event_documentLoadComplete
	except Exception:
		_log().error("ClassicSpeech: Linda does not say when a page has been loaded", exc_info=True)
		return lambda: None

	@functools.wraps(read)
	def loaded(document, success=True):
		read(document, success=success)
		if success:
			handle(document)

	@functools.wraps(completed)
	def load_complete(document, *args, **kwargs):
		completed(document, *args, **kwargs)
		handle(document)

	routes = {"_loadBufferDone": loaded, "event_documentLoadComplete": load_complete}
	for name, wrapper in routes.items():
		setattr(buffer_class, name, wrapper)

	def restore():
		for name, wrapper in routes.items():
			if vars(buffer_class).get(name) is wrapper:
				# Both are the base class's own methods.
				delattr(buffer_class, name)

	return restore


# -- Microsoft Edge ----------------------------------------------------------------------------------

#: Edge's notifications known by their words. On Windows Edge names the kind of each one. On Linux
#: it sends the words alone, and these are the only ones ClassicSpeech knows for certain.
EDGE_WORDS = {
	"Loading page": "PageLoading",
	"Loading complete": "PageLoading",
}


def route_announcements(app_module, handle):
	"""Give ``handle(None, words, speak)`` the words a program announces without an object for them.

	Linda speaks those itself, without an event that an app module could see. Returns a function
	that undoes it.
	"""
	try:
		atspi = _module("linuxPlatform.atspi.handler")
		speak = atspi._speakAnnouncement
	except Exception:
		_log().debug("ClassicSpeech: Linda's announcements stay as they are", exc_info=True)
		return lambda: None

	@functools.wraps(speak)
	def announced(text, node):
		def as_linda_does():
			speak(text, node)

		if atspi.processIDOf(node) == app_module.processID:
			handle(None, text, as_linda_does)
		else:
			as_linda_does()

	atspi._speakAnnouncement = announced

	def restore():
		if atspi._speakAnnouncement is announced:
			atspi._speakAnnouncement = speak

	return restore

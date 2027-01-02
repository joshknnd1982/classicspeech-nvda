"""Run NVDA's own configuration, synthesizer and speech queue code without NVDA.

``start(nvda_source)`` imports the real ``config``, ``synthDriverHandler`` and
``speech.manager`` from an NVDA source tree and returns a ``RealSpeech``: a
running ``config.conf``, two test synthesizers and a speech manager. Only the
parts around them, such as the log, the registry and the GUI, are stand-ins.

The stand-ins stay in ``sys.modules``, so a harness that uses this module must
not import NVDA's stubs from another harness in the same process.
"""
from __future__ import annotations

import builtins
import contextlib
import os
import re
import sys
import tempfile
import types
from pathlib import Path


class _Log:
	"""NVDA's log: keeps errors, so a test can see what NVDA would have logged."""

	DEBUG_UNREDACTED, DEBUG, IO, DEBUGWARNING, INFO, WARNING, OFF = 9, 10, 12, 15, 20, 30, 100

	def __init__(self):
		self.errors = []

	def isEnabledFor(self, _level):
		return False

	def _ignore(self, *_args, **_kwargs):
		return None

	def _error(self, message="", *args, **_kwargs):
		text = str(message) % args if args else str(message)
		problem = sys.exc_info()[1]
		self.errors.append(f"{text}: {problem!r}" if problem else text)

	error = exception = critical = _error

	def __getattr__(self, _name):
		return self._ignore


def _module(name, **members):
	module = types.ModuleType(name)
	module.__dict__.update(members)
	sys.modules[name] = module
	return module


def _anything(name):
	"""A module whose every member exists, for Windows code the tests never call."""
	module = _module(name)
	module.__getattr__ = lambda member: types.SimpleNamespace() if not member.startswith("__") else _missing(member)
	return module


def _missing(name):
	raise AttributeError(name)


@contextlib.contextmanager
def _fault_tolerant_file(name):
	with open(name, "wb") as stream:
		yield stream


class _TrackedObject:
	pass


class _SettingsRing:
	def __init__(self, _synth):
		pass

	def updateSupportedSettings(self, _synth):
		pass


def python_can_run(nvda_source) -> bool:
	"""True when this Python is at least the one NVDA ships in that version: 3.15 for NVDA 2027.1."""
	versions = Path(nvda_source).parent / ".python-versions"
	if not versions.is_file():  # NVDA 2025, which ships Python 3.11
		return Path(nvda_source).is_dir() and sys.version_info[:2] >= (3, 11)
	needed = re.search(r"cpython-(\d+)\.(\d+)", versions.read_text(encoding="utf-8"))
	return sys.version_info[:2] >= (int(needed[1]), int(needed[2]))


def _install_stand_ins(nvda_source, folder):
	log = _Log()
	builtins._ = lambda text: text
	builtins.pgettext = lambda _context, text: text
	builtins.ngettext = lambda single, plural, count: single if count == 1 else plural
	_module("logHandler", log=log, Logger=_Log)
	_module(
		"globalVars",
		appArgs=types.SimpleNamespace(configPath=folder, secure=False, launcher=False, disableAddons=False),
		appDir=str(nvda_source),
		settingsRing=None,
	)
	_module(
		"NVDAState",
		WritePaths=types.SimpleNamespace(
			configDir=folder,
			nvdaConfigFile=os.path.join(folder, "nvda.ini"),
			profilesDir=os.path.join(folder, "profiles"),
			profileTriggersFile=os.path.join(folder, "profileTriggers.ini"),
			getProfileConfigFile=lambda name: os.path.join(folder, "profiles", name + ".ini"),
		),
		shouldWriteToDisk=lambda: True,
		isRunningAsSource=lambda: True,
		_allowDeprecatedAPI=lambda: False,
	)
	_module("addonAPIVersion", CURRENT=(2026, 1, 0), BACK_COMPAT_TO=(2026, 1, 0))
	_module("buildVersion", version_year=2026, version_major=1, version_minor=0)
	# NVDA 2025 asks for the Windows version as it is imported; these tests also run on Linux.
	_module("winVersion", getWinVer=lambda: 10, WIN10=10)
	_module("garbageHandler", TrackedObject=_TrackedObject)
	_module("fileUtils", FaultTolerantFile=_fault_tolerant_file)
	_module("synthSettingsRing", SynthSettingsRing=_SettingsRing)
	_module("languageHandler", getLanguageDescription=lambda code: code, getLanguage=lambda: "en")
	_module("speechDictHandler", loadVoiceDict=lambda _synth: None)
	for name in ("easeOfAccess", "shlobj", "inputCore", "winBindings", "winBindings.shell32", "winBindings.advapi32"):
		_anything(name)
	sys.modules["winBindings"].__path__ = []
	try:
		import winreg  # noqa: F401
	except ImportError:
		_anything("winreg")
	# Settings of add-ons in NVDA's YAML format; it needs PyYAML.
	_module("config.configSections", _loadCustomSections=lambda *_args, **_kwargs: None)
	queue = []
	_module(
		"queueHandler",
		eventQueue=queue,
		queueFunction=lambda target, function, *args, **kwargs: target.append((function, args, kwargs)),
	)
	# NVDA's speech package without speech.speech, which needs all of NVDA.
	speech = _module("speech", cancelSpeech=lambda: None)
	speech.__path__ = [str(Path(nvda_source, "speech"))]
	_module("speech.languageHandling", shouldSwitchVoice=lambda: True)
	return log, queue


def _define_synthesizers(handler, commands, names, log):
	"""Two synthesizers that note how they spoke each text, and speak only when told to."""
	from autoSettingsUtils.driverSetting import BooleanDriverSetting, NumericDriverSetting

	class TestSynthesizer(handler.SynthDriver):
		supportedSettings = (
			handler.SynthDriver.VoiceSetting(),
			handler.SynthDriver.VariantSetting(),
			handler.SynthDriver.RateSetting(),
			BooleanDriverSetting("rateBoost", "Rate boost"),
			handler.SynthDriver.PitchSetting(),
			NumericDriverSetting("volume", "Volume"),
		)
		supportedCommands = {commands.IndexCommand, commands.PitchCommand}
		supportedNotifications = {handler.synthIndexReached, handler.synthDoneSpeaking}
		#: (synthesizer, voice, variant, rate, text) of everything spoken, in order.
		spoken = []
		loaded = []

		@classmethod
		def check(cls):
			return True

		def __init__(self):
			super().__init__()
			self.__dict__["_values"] = {
				"voice": "first", "variant": "plain", "rate": 50, "rateBoost": False, "pitch": 50, "volume": 100,
			}
			self._waiting = []
			type(self).loaded.append(self.name)

		def _get_availableVoices(self):
			return {name: handler.VoiceInfo(name, name, "en") for name in ("first", "second", "third")}

		def _get_availableVariants(self):
			return {name: handler.VoiceInfo(name, name, "en") for name in ("plain", "warm")}

		def _get_language(self):
			return "en"

		def speak(self, sequence):
			text = "".join(item for item in sequence if isinstance(item, str))
			if text:
				self.spoken.append((self.name, self.voice, self.variant, self.rate, text))
			self._waiting.extend(item.index for item in sequence if isinstance(item, commands.IndexCommand))
			self._waiting.append(None)

		def cancel(self):
			self._waiting.clear()

		def terminate(self):
			super().terminate()
			self._unloaded = True

	def accessors(name):
		def get(self):
			return self._values[name]

		def set_(self, value):
			if self.__dict__.get("_unloaded"):
				# Many synthesizers crash NVDA when they are used after that.
				log.error(f"{self.name}: {name} was set after the synthesizer was unloaded")
			self._values[name] = value
			if name == "voice":
				# Many synthesizers give a newly chosen voice its own default rate.
				self._values["rate"] = {"first": 50, "second": 55, "third": 60}.get(value, 50)

		return get, set_

	members = {}
	for name in ("voice", "variant", "rate", "rateBoost", "pitch", "volume"):
		members["_get_" + name], members["_set_" + name] = accessors(name)
	for driver_name in names:
		driver = type("SynthDriver", (TestSynthesizer,), {"name": driver_name, "description": driver_name, **members})
		_module("synthDrivers." + driver_name, SynthDriver=driver)
	return TestSynthesizer


class RealSpeech:
	"""NVDA's configuration, synthesizers and speech queue, speaking with the synthesizer ``mine``."""

	def __init__(self, nvda_source):
		self._folder = tempfile.TemporaryDirectory()
		os.makedirs(os.path.join(self._folder.name, "profiles"))
		sys.path.insert(0, str(nvda_source))
		self.log, self._queue = _install_stand_ins(nvda_source, self._folder.name)
		import config

		self.config = config
		self.manager = None
		self._write_user_settings()
		config.conf = config.ConfigManager()
		import synthDriverHandler
		from speech import commands

		self.handler = synthDriverHandler
		self.commands = commands
		self.synthesizer = _define_synthesizers(synthDriverHandler, commands, ("mine", "other"), self.log)
		from speech import manager, priorities

		self.priorities = priorities.Spri
		synthDriverHandler.initialize()
		self.manager = manager.SpeechManager()
		sys.modules["speech"].cancelSpeech = self.cancel
		self.restart()

	def _write_user_settings(self):
		folder = self._folder.name
		self.ini = Path(folder, "nvda.ini")
		self.ini.write_text(
			"[speech]\n\tsynth = mine\n\t[[mine]]\n\t\tvoice = first\n\t\tvariant = plain\n\t\trate = 42\n"
			"\t\trateBoost = False\n\t\tpitch = 50\n\t\tvolume = 100\n[presentation]\n\treportTooltips = False\n",
			encoding="utf-8",
		)

	def restart(self):
		"""Start again with the user's settings, as after an NVDA restart."""
		self.cancel()
		self._queue.clear()
		if self.driver is not None:
			self.handler.setSynth(None)
		self._write_user_settings()
		for profile in Path(self._folder.name, "profiles").iterdir():
			profile.unlink()
		self.config.conf = self.config.ConfigManager()
		if not self.handler.setSynth("mine"):
			raise AssertionError(self.log.errors)
		self.spoken.clear()
		self.synthesizer.loaded.clear()
		self.log.errors.clear()

	def close(self):
		self._folder.cleanup()

	@property
	def conf(self):
		return self.config.conf

	@property
	def driver(self):
		return self.handler.getSynth()

	@property
	def spoken(self):
		return self.synthesizer.spoken

	def stack(self):
		return list(self.conf.profiles)

	def voice_settings(self):
		"""The saved settings of the user's own synthesizer, as NVDA would write them to nvda.ini."""
		return {key: str(value) for key, value in self.conf.profiles[0]["speech"]["mine"].items()}

	def write_profile(self, name, text):
		"""Make a configuration profile, as NVDA's Configuration Profiles dialog does."""
		path = Path(self._folder.name, "profiles", name + ".ini")
		path.write_text(text, encoding="utf-8")
		return path

	def program(self, name):
		"""The trigger of a program whose configuration profile has the same name."""
		self.conf.triggersToProfiles["app:" + name] = name
		trigger = self.config.ProfileTrigger()
		trigger.spec = "app:" + name
		return trigger

	def switch_program(self, old=None, new=None):
		"""The user goes from one program to another, as ``appModuleHandler.handleAppSwitch`` does it."""
		with self.conf.atomicProfileSwitch():
			if old is not None:
				old.exit()
			if new is not None:
				new.enter()

	def speak(self, sequence, priority=None):
		self.manager.speak(list(sequence), self.priorities.NORMAL if priority is None else priority)

	def cancel(self):
		if self.driver is not None:
			self.manager.cancel()

	def _run_queue(self):
		while self._queue:
			function, args, kwargs = self._queue.pop(0)
			function(*args, **kwargs)

	def step(self):
		"""Let the synthesizer finish its next piece of speech. Returns False when it is silent."""
		self._run_queue()
		driver = self.driver
		if not driver._waiting:
			return False
		index = driver._waiting.pop(0)
		if index is None:
			self.handler.synthDoneSpeaking.notify(synth=driver)
		else:
			self.handler.synthIndexReached.notify(synth=driver, index=index)
		self._run_queue()
		return True

	def finish(self):
		"""Speak everything in the queue."""
		for _count in range(1000):
			if not self.step():
				return
		raise AssertionError("NVDA never stopped speaking")


def start(nvda_source) -> RealSpeech:
	return RealSpeech(Path(nvda_source))

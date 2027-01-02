"""ClassicSpeech's temporary voices in NVDA's own speech queue and configuration.

Voice profiles and scheme voices push a temporary configuration profile while
they speak. NVDA 2027.1 changed how its configuration, synthesizers and speech
queue do that, so these tests run NVDA's real code (``nvda_real_speech``), from
the source tree in ``CLASSICSPEECH_NVDA_MASTER``. Whatever happens while a
temporary voice speaks, the user's own voice speaks afterwards, the saved voice
settings are unchanged, and NVDA logs no error.
"""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / "tests"):
	if str(folder) not in sys.path:
		sys.path.insert(0, str(folder))

import nvda_real_speech  # noqa: E402

NVDA_SOURCE = Path(os.environ.get("CLASSICSPEECH_NVDA_MASTER", "")).absolute() / "source"

try:
	import configobj  # noqa: F401

	_REASON = "" if nvda_real_speech.python_can_run(NVDA_SOURCE) else "this NVDA source needs a newer Python"
except ImportError:
	_REASON = "needs configobj, which NVDA bundles"

PROFILE_VOICE = {"voice": "second", "variant": "warm", "rate": 70, "rateBoost": True, "pitch": 50, "volume": 100}
SCHEME_VOICE = {"voice": "third", "variant": "plain", "rate": 20, "rateBoost": False, "pitch": 50, "volume": 100}


@unittest.skipIf(_REASON, _REASON)
class TemporaryVoiceTests(unittest.TestCase):
	nvda = None

	@classmethod
	def setUpClass(cls):
		cls.nvda = nvda_real_speech.start(NVDA_SOURCE)
		cls.settings_open = False
		gui = types.ModuleType("gui")
		gui.shouldConfigProfileTriggersBeSuspended = lambda: cls.settings_open
		sys.modules["gui"] = gui

	@classmethod
	def tearDownClass(cls):
		cls.nvda.close()

	def setUp(self):
		type(self).settings_open = False
		self.nvda.restart()
		self.base = self.nvda.conf.profiles[0]
		self.settings = self.nvda.voice_settings()

	# -- helpers ----------------------------------------------------------------
	def _in_voice(self, text, snapshot=PROFILE_VOICE, preview=False):
		from _speech_core.voice_profile_runtime import make_voice_profile_overlay_trigger

		trigger = make_voice_profile_overlay_trigger(
			"focusNavigation", self.nvda.conf, self.nvda.driver, dict(snapshot), preview=preview
		)
		return self._with_trigger(trigger, text)

	def _in_other_synthesizer(self, text, settings=None):
		from _speech_core.voice_profile_trigger import CrossSynthProfileTrigger

		return self._with_trigger(CrossSynthProfileTrigger("role.LINK", "other", settings or {"voice": "third", "rate": 80}), text)

	def _with_trigger(self, trigger, text):
		command = self.nvda.commands.ConfigProfileTriggerCommand
		return [command(trigger, True), *(text if isinstance(text, list) else [text]), command(trigger, False)]

	def _heard(self):
		"""The text, synthesizer, voice and rate of everything spoken."""
		return [(text, synth, voice, rate) for synth, voice, _variant, rate, text in self.nvda.spoken]

	def _assert_back_to_normal(self, settings=None):
		nvda = self.nvda
		self.assertEqual(nvda.log.errors, [])
		self.assertEqual(nvda.stack(), [self.base], "no temporary profile is left")
		self.assertEqual(nvda.driver.name, "mine")
		nvda.spoken.clear()
		nvda.speak(["afterwards"])
		nvda.finish()
		self.assertEqual(nvda.spoken, [("mine", "first", "plain", 42, "afterwards")])
		self.assertEqual(nvda.voice_settings(), settings or self.settings)
		self.assertEqual(nvda.conf["speech"]["synth"], "mine")
		nvda.conf.save()
		self.assertEqual(nvda.voice_settings(), settings or self.settings)
		self.assertNotIn("warm", nvda.ini.read_text(encoding="utf-8"))
		self.assertEqual(nvda.log.errors, [])

	# -- voices of the synthesizer in use -----------------------------------------
	def test_a_voice_profile_speaks_with_its_voice_and_the_users_voice_follows(self):
		self.nvda.speak(["before", *self._in_voice("profile"), "after"])
		self.nvda.finish()
		self.assertEqual(
			self._heard(),
			[("before", "mine", "first", 42), ("profile", "mine", "second", 70), ("after", "mine", "first", 42)],
		)
		self._assert_back_to_normal()

	def test_the_same_voice_profile_speaks_again_and_again(self):
		for _count in range(5):
			self.nvda.speak(self._in_voice("profile"))
			self.nvda.finish()
		self.assertEqual(self._heard(), [("profile", "mine", "second", 70)] * 5)
		self._assert_back_to_normal()

	def test_canceled_speech_gives_the_users_voice_back(self):
		self.nvda.speak(self._in_voice("profile"))
		self.assertEqual(self.nvda.driver.voice, "second")
		self.nvda.cancel()
		self.assertEqual((self.nvda.driver.voice, self.nvda.driver.rate), ("first", 42))
		self._assert_back_to_normal()

	def test_a_scheme_voice_inside_a_voice_profile_returns_to_the_profile_voice(self):
		self.nvda.speak(self._in_voice(["profile", *self._in_voice("link", SCHEME_VOICE), "profile again"]))
		self.nvda.finish()
		self.assertEqual(
			self._heard(),
			[("profile", "mine", "second", 70), ("link", "mine", "third", 20), ("profile again", "mine", "second", 70)],
		)
		self._assert_back_to_normal()

	def test_canceling_a_scheme_voice_inside_a_voice_profile_ends_both(self):
		self.nvda.speak(self._in_voice(["profile", *self._in_voice("link", SCHEME_VOICE), "never heard"]))
		while self._heard()[-1][0] != "link":
			self.assertTrue(self.nvda.step())
		self.nvda.cancel()
		self._assert_back_to_normal()

	def test_urgent_speech_interrupts_a_voice_profile_which_then_goes_on(self):
		self.nvda.speak(self._in_voice(["profile", self.nvda.commands.EndUtteranceCommand(), "more"]))
		self.nvda.speak(["urgent"], self.nvda.priorities.NOW)
		self.nvda.finish()
		heard = self._heard()
		self.assertIn(("urgent", "mine", "first", 42), heard)
		self.assertEqual(heard[-1], ("more", "mine", "second", 70))
		self._assert_back_to_normal()

	def test_an_urgent_message_with_its_own_voice_interrupts_a_voice_profile(self):
		self.nvda.speak(self._in_voice(["profile", self.nvda.commands.EndUtteranceCommand(), "more"]))
		self.nvda.speak(self._in_voice("urgent", SCHEME_VOICE), self.nvda.priorities.NOW)
		self.nvda.finish()
		heard = self._heard()
		self.assertIn(("urgent", "mine", "third", 20), heard)
		self.assertEqual(heard[-1], ("more", "mine", "second", 70))
		self._assert_back_to_normal()

	# -- voices of another synthesizer ----------------------------------------------
	def test_another_synthesizer_speaks_one_item_and_the_users_returns(self):
		self.nvda.speak(["before", *self._in_other_synthesizer("link"), "after"])
		self.nvda.finish()
		self.assertEqual(
			self._heard(),
			[("before", "mine", "first", 42), ("link", "other", "third", 80), ("after", "mine", "first", 42)],
		)
		self.assertNotIn("other", self.base["speech"], "its voice is not saved as the user's settings for it")
		self._assert_back_to_normal()

	def test_canceled_speech_loads_the_users_synthesizer_again(self):
		self.nvda.speak(self._in_other_synthesizer("link"))
		self.assertEqual(self.nvda.driver.name, "other")
		self.nvda.cancel()
		self.assertNotIn("other", self.base["speech"])
		self._assert_back_to_normal()

	def test_the_users_own_settings_for_the_other_synthesizer_stay(self):
		self.base["speech"]["other"] = {"voice": "first", "rate": "33"}
		for canceled in (False, True):
			self.nvda.speak(self._in_other_synthesizer("link"))
			if canceled:
				self.nvda.cancel()
			else:
				self.nvda.finish()
			self.nvda.conf.save()
			self.assertEqual((self.base["speech"]["other"]["voice"], self.base["speech"]["other"]["rate"]), ("first", "33"))
		self._assert_back_to_normal()

	def test_another_synthesizer_inside_a_voice_profile(self):
		self.nvda.speak(self._in_voice(["profile", *self._in_other_synthesizer("link"), "profile again"]))
		self.nvda.finish()
		self.assertEqual(
			[entry[:3] for entry in self._heard()],
			[("profile", "mine", "second"), ("link", "other", "third"), ("profile again", "mine", "second")],
		)
		self._assert_back_to_normal()

	# -- settings changed while a temporary voice speaks ---------------------------------
	def _change_settings(self):
		self.nvda.conf["presentation"]["reportTooltips"] = True
		self.nvda.conf["speech"]["symbolLevel"] = 300

	def _assert_settings_changed(self, speech=True):
		for where in (self.base, self.nvda.conf):
			self.assertEqual(str(where["presentation"]["reportTooltips"]), "True")
			if speech:
				self.assertEqual(str(where["speech"]["symbolLevel"]), "300")

	def test_settings_changed_while_a_temporary_voice_speaks_are_kept(self):
		for name, sequence in (("profile", self._in_voice), ("other synthesizer", self._in_other_synthesizer)):
			for canceled in (False, True):
				with self.subTest(voice=name, canceled=canceled):
					self.setUp()
					self.nvda.speak(sequence("speaking"))
					self._change_settings()
					if canceled:
						self.nvda.cancel()
					else:
						self.nvda.finish()
					# Speech settings belong to the synthesizers being switched.
					self._assert_settings_changed(speech=name == "profile")
					self._assert_back_to_normal()

	def test_settings_changed_in_nested_voices_are_kept_when_speech_is_canceled(self):
		self.nvda.speak(self._in_voice(["profile", *self._in_voice("link", SCHEME_VOICE), "never heard"]))
		while self._heard()[-1][0] != "link":
			self.assertTrue(self.nvda.step())
		self._change_settings()
		self.nvda.cancel()
		self._assert_settings_changed()
		self._assert_back_to_normal()

	def test_saving_the_configuration_while_a_temporary_voice_speaks_saves_the_users_voice(self):
		for sequence in (self._in_voice, self._in_other_synthesizer):
			with self.subTest(voice=sequence.__name__):
				self.setUp()
				self.nvda.speak(sequence("speaking"))
				self.nvda.conf.save()
				saved = self.nvda.ini.read_text(encoding="utf-8")
				self.assertIn("voice = first", saved)
				self.assertNotIn("second", saved)
				self.assertNotIn("third", saved)
				self.nvda.finish()
				self._assert_back_to_normal()

	def test_a_change_through_the_settings_backup_reaches_the_saved_settings_and_the_voice_goes_on(self):
		from _speech_core import nvda_settings_backup

		with tempfile.TemporaryDirectory() as folder:
			nvda_settings_backup._CONFIG_FOLDER_OVERRIDE = folder
			try:
				self.nvda.speak(self._in_voice(["profile", self.nvda.commands.EndUtteranceCommand(), "more"]))
				nvda_settings_backup.set_nvda_setting(("presentation",), "reportTooltips", True)
				self.assertEqual(self.base["presentation"]["reportTooltips"], True)
				self.assertEqual(self.nvda.conf["presentation"]["reportTooltips"], True)
				self.assertEqual(len(self.nvda.stack()), 2)
				self.nvda.conf.save()
				self.nvda.finish()
				self.assertEqual(self._heard()[-1], ("more", "mine", "second", 70))
				self.assertEqual(self.base["presentation"]["reportTooltips"], True)
				# Reset All ClassicSpeech Settings edits the profile itself; NVDA must read it again.
				nvda_settings_backup.restore_nvda_settings()
				self.assertEqual(str(self.nvda.conf["presentation"]["reportTooltips"]), "False")
			finally:
				nvda_settings_backup._CONFIG_FOLDER_OVERRIDE = None
		self._assert_back_to_normal()

	# -- pauses and previews -----------------------------------------------------------
	def test_voices_pause_while_settings_are_open(self):
		for sequence in (self._in_voice, self._in_other_synthesizer):
			type(self).settings_open = True
			self.nvda.speak(sequence("speaking"))
			self.nvda.finish()
			type(self).settings_open = False
		self.assertEqual(self._heard(), [("speaking", "mine", "first", 42)] * 2)
		self._assert_back_to_normal()

	def test_the_users_new_rate_is_kept(self):
		self.nvda.driver.rate = 61
		self.nvda.driver.saveSettings()
		self.nvda.speak(self._in_voice("profile"))
		self.nvda.finish()
		self.assertEqual(self.nvda.driver.rate, 61)
		self.assertEqual(self.nvda.voice_settings(), {**self.settings, "rate": "61"})

	def _preview(self):
		# Loaded on its own: the settings package around it needs wx and NVDA's GUI.
		path = ROOT / "_speech_core" / "settings" / "voice_profiles_preview.py"
		spec = importlib.util.spec_from_file_location("classicSpeechPreviewUnderTest", path)
		preview = importlib.util.module_from_spec(spec)
		sys.modules[spec.name] = preview
		spec.loader.exec_module(preview)
		nvda = self.nvda
		action = nvda.handler.synthChanged.__class__
		controller = preview.VoiceProfilePreviewController(
			PROFILE_VOICE, "preview", speak=nvda.speak, index_command_factory=nvda.commands.IndexCommand,
			events=preview.PreviewEvents(
				nvda.handler.synthIndexReached, nvda.handler.synthDoneSpeaking, nvda.handler.synthChanged, action()
			),
			scheduler=lambda _seconds, _callback: None, token_factory=lambda: 12345,
			active_synth_getter=nvda.handler.getSynth,
		)
		controller.start()
		return controller

	def test_an_urgent_message_during_a_preview_never_saves_the_previewed_voice(self):
		type(self).settings_open = True
		controller = self._preview()
		self.assertEqual(self.nvda.driver.voice, "second")
		self.nvda.speak(self._in_voice("urgent", SCHEME_VOICE), self.nvda.priorities.NOW)
		self.nvda.finish()
		controller.cancel()
		type(self).settings_open = False
		self._assert_back_to_normal()

	def test_after_a_preview_the_synthesizer_saves_its_settings_again(self):
		# NVDA keeps only weak references to the preview's handlers; the dialog holds the preview itself.
		controller = self._preview()
		self.nvda.finish()
		self.assertEqual(controller.state, "finished")
		self.assertEqual(self._heard(), [("preview", "mine", "second", 70)])
		self.nvda.driver.rate = 61
		self.nvda.driver.saveSettings()
		self.assertEqual(self.nvda.voice_settings(), {**self.settings, "rate": "61"})


if __name__ == "__main__":
	unittest.main()

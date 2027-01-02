# ClassicSpeech 1.19

ClassicSpeech 1.19 works with NVDA 2027.1, which is in beta testing.

Supported NVDA versions: 2025.1 through 2027.1.

## What's new

* ClassicSpeech now works with **NVDA 2027.1**. NVDA 2027.1 turns ClassicSpeech 1.18 off, because 1.18 was made for earlier versions of NVDA. If you turned it on again yourself, text that should be spoken with a voice profile, or with a voice from a speech and sound scheme, was spoken in your normal voice.
* NVDA 2027.1 saves your voice settings more often than earlier versions did. ClassicSpeech makes sure it never saves the voice of a voice profile, or a voice you are only previewing, as your own voice.
* In NVDA 2025.1 through 2026.3, ClassicSpeech works as it did before.

If you plan to install NVDA 2027.1, install ClassicSpeech 1.19 first. Then NVDA keeps ClassicSpeech turned on when it updates.

## Details

### What changed in NVDA

While a voice profile or a scheme's voice speaks, ClassicSpeech puts a temporary configuration profile on top of NVDA's own, and takes it away afterwards. NVDA 2027.1 changed how that is done:

* NVDA is now told the whole new set of profiles at once. It no longer notices a change made to the set it already has, so ClassicSpeech 1.18's voices never took effect, and NVDA's log got an error each time.
* While speech is being canceled, NVDA now makes all profile changes together at the end.
* NVDA now saves the synthesizer's settings before every such change.

### What ClassicSpeech does now

* Every change of NVDA's profiles goes through a few functions in `_speech_core/nvda_settings_backup.py`. They use the new way in NVDA 2027.1 and the earlier way in NVDA 2025.1 through 2026.3.
* A setting you change while a voice profile is speaking still reaches your own settings, also when speech is canceled at that moment.
* While a voice preview plays in Voice Profiles, NVDA can't save that synthesizer's settings. They are saved as usual again when the preview ends.

## Installation

Use **Check for Updates...** in the ClassicSpeech menu (NVDA menu → Preferences → ClassicSpeech). Or download `ClassicSpeech-1.19.nvda-addon`, open it from Windows Explorer and accept NVDA's installation prompt. Restart NVDA when prompted. Your settings are kept.

## Verification

* Full local harness gate: every harness passes with the source code of the NVDA 2027.1 beta and of NVDA's development version on Python 3.15, and with that of NVDA 2026.3.3 on Python 3.11 and 3.14.
* The new `tests/classic_speech_nvda_profile_switch_harness.py` runs NVDA's own configuration, synthesizer and speech queue code with two test synthesizers. It covers voice profiles and scheme voices, one inside the other, on the same and on another synthesizer; canceled and interrupted speech; settings changed or saved while a voice speaks; and previews. It passes with NVDA 2025.1, 2026.3.3, 2027.1 beta and NVDA's development version. ClassicSpeech 1.18 fails it with NVDA 2027.1.
* These changes have passed the automated tests but have not yet been tried live in NVDA.

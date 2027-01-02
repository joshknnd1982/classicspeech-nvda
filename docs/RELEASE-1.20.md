# ClassicSpeech 1.20

ClassicSpeech 1.20 lets NVDA switch configuration profiles while a voice profile is speaking.

Supported NVDA versions: 2025.1 through 2027.1.

## What's new

* If a program has its own NVDA **configuration profile**, NVDA now always switches to it. Before, when you went to that program while a voice profile or a voice from a speech and sound scheme was speaking, NVDA kept the settings you had before, until you left the program and came back.
* The same is true when you turn a configuration profile on or off by hand at such a moment. That failed before, too.
* A setting you change while such a voice is speaking is saved in the configuration profile you were using then, even if you go to another program before the voice ends.
* After a scheme's voice from another synthesizer spoke in the middle of a voice profile, ClassicSpeech could send settings to a synthesizer NVDA had already unloaded. That can crash some synthesizers. It no longer happens.

## Details

### Why it failed

While a voice profile or a scheme's voice speaks, ClassicSpeech puts a temporary configuration profile on top of yours. When you go to a program with its own configuration profile, NVDA first looks at the topmost profile, to see whether you turned it on by hand. NVDA didn't know the temporary one, so it stopped with an error in its log, and the program's profile wasn't used. This was so in every NVDA version ClassicSpeech supports.

### What ClassicSpeech does now

* While a temporary profile is on, ClassicSpeech takes it away for the moment in which NVDA changes your own profiles, and puts it back on top. NVDA puts your profiles in the order it always uses, with one you turned on by hand above the program's. The voice that is speaking goes on.
* NVDA's other parts, such as braille, hear of the change once. When the voice ends, NVDA's own code is back as it was.
* If the program's configuration profile names another synthesizer, NVDA stops the speech and loads it, as it does without ClassicSpeech.
* When a voice profile ends, ClassicSpeech gives your voice back only to a synthesizer that NVDA still has loaded.

## Installation

Use **Check for Updates...** in the ClassicSpeech menu (NVDA menu → Preferences → ClassicSpeech). Or download `ClassicSpeech-1.20.nvda-addon`, open it from Windows Explorer and accept NVDA's installation prompt. Restart NVDA when prompted. Your settings are kept.

## Verification

* Full local harness gate: every harness passes with the source code of the NVDA 2027.1 beta on Python 3.15 and with that of NVDA 2026.3.3 on Python 3.11.
* `tests/classic_speech_nvda_profile_switch_harness.py` runs NVDA's own configuration, synthesizer and speech queue code. New in it: going to a program with a configuration profile, from one such program to another, and out of it, while a voice profile, a scheme's voice in it, or another synthesizer speaks; profiles turned on and off by hand; a program that wants another synthesizer; settings changed just before the switch; and a program's profile that can't be read. It passes with NVDA 2025.1, 2026.3.3, 2027.1 beta and NVDA's development version. ClassicSpeech 1.19 fails it with each of them.
* These changes have passed the automated tests but have not yet been tried live in NVDA.

# ClassicSpeech

ClassicSpeech is an NVDA add-on for configurable speech verbosity, conservative text and number processing, Web / Browse Mode tools, and same-synth Voice Profiles.

> **Current release:** [ClassicSpeech 1.20](https://github.com/joshknnd1982/classicspeech-nvda/releases/tag/v1.20) lets NVDA switch to a program's own configuration profile, or to one you turn on by hand, while a voice profile or a scheme's voice is speaking. 1.19 works with NVDA 2027.1, which changed how a voice profile's or a scheme's voice is turned on while it speaks. 1.18 says Control+Space in File Explorer's list of files the way JAWS does: "not selected" and then the file's name when you unselect a file, and just "selected" when you select one. 1.17 makes an unread message in Microsoft Outlook's message list start with "unread" again as you move to it; NVDA had asked Outlook before Outlook could answer, and said "unread" only in a second reading of the whole message, which you seldom heard. 1.16 says "selected" when you select an item yourself, such as a file with Control+Space in File Explorer, whatever **List item state reporting** is set to; with its default, Say not selected, you heard only the file's name. 1.15 makes **NVDA+E**, and the "default" that **Announce default button in dialogs** adds, name a dialog's real default button, the one Enter presses from its other controls, even while focus is on another button: OK in NVDA's settings dialogs, Open (a split button) in the Windows file dialog LibreOffice and most programs use, and the default button of message boxes, property sheets, other programs' dialogs and web forms. When nothing reports it, NVDA+E looks at how the dialog's buttons are drawn on the screen, and asks you to turn off NVDA's Screen Curtain when it hides them. 1.14 adds **Give ClassicSpeech messages priority over NVDA speech** on the Misc page, so ClassicSpeech's own messages, such as the speech hook loaded message, are spoken in full and only a key press stops them, and lets a speech and sound scheme replace the sounds NVDA itself plays (browse and focus mode, auto-suggestions, spelling errors, the screen curtain, Remote Access, NVDA starting and exiting) from the new **NVDA sounds** category. 1.13 puts each release's notes inside the add-on, as the `changelog` in its manifest, so NVDA 2026.1 and later show them when you choose **What's new** for ClassicSpeech in the Add-on Store. 1.12 makes the keyboard layout menu NVDA opens while you add an input gesture read its first item, makes every row of the Speech and Sound Schemes tree readable (rows named after NVDA's own words, such as "menu" and "selected", were silent), and offers the two Hotkeys multiple-choice settings as lists of checkboxes, the way NVDA's Document Formatting page offers Spelling or grammar errors. 1.11 makes every Speech and Sound Schemes item do what you configured: an item's voice and sound follow the text they describe however you read it, a voice your synthesizer cannot hear as a speech command is applied to the synthesizer itself, and an object's states are used on the object. An update offer now shows the release notes in a read-only edit box you can read with the arrow keys. 1.09 fixes Reset All ClassicSpeech Settings, which froze NVDA, and asks with a Yes/No dialog before it resets. 1.08 keeps NVDA settings changed while a voice profile's voice is speaking, and makes Cancel in Web / Browse Mode Settings put everything back. 1.07 moved all ClassicSpeech settings into their own file, `%APPDATA%\nvda\ClassicSpeech\settings.ini`, puts NVDA back the way it was when you reset or remove ClassicSpeech, and checks GitHub for updates. See the [1.20](docs/RELEASE-1.20.md), [1.19](docs/RELEASE-1.19.md), [1.18](docs/RELEASE-1.18.md), [1.17](docs/RELEASE-1.17.md), [1.16](docs/RELEASE-1.16.md), [1.15](docs/RELEASE-1.15.md), [1.14](docs/RELEASE-1.14.md), [1.13](docs/RELEASE-1.13.md), [1.12](docs/RELEASE-1.12.md), [1.11](docs/RELEASE-1.11.md), [1.09](docs/RELEASE-1.09.md), [1.08](docs/RELEASE-1.08.md) and [1.07](docs/RELEASE-1.07.md) release notes, and the [1.06](docs/RELEASE-1.06.md), [1.05](docs/RELEASE-1.05.md), [1.04](docs/RELEASE-1.04.md), [1.03](docs/RELEASE-1.03.md) and [1.02](docs/RELEASE-1.02.md) notes for earlier changes. The `main` branch remains active development; commits after a release may not yet have completed live NVDA validation.

On Linux, ClassicSpeech runs in Linda, the screen reader of Sona Linux, from its own Nix package. See [ClassicSpeech for Linda](linux/README.md).

## Settings access

All ClassicSpeech settings are available from **NVDA menu → Preferences → ClassicSpeech**:

- **General Settings**
- **Web / Browse Mode Settings**
- **Voice Profiles**
- **Speech and Sound Schemes**

The same commands appear in NVDA's **Input Gestures** dialog under the **ClassicSpeech** category, together with commands that turn speech and sound schemes on or off, switch to the next scheme, and open the user guide. They intentionally have **no default gestures**, so they do not compete with gestures supplied by other add-ons. Assign a gesture there only if it suits your configuration.

## User guide

The user guide explains every setting and command. Open it from NVDA's **Add-on Store**: on the **Installed add-ons** tab, select ClassicSpeech, press the Applications key or Shift+F10, and choose **Help**. You can also assign a gesture to **Opens the ClassicSpeech user guide** in Input Gestures. The guide's source is [doc/en/readme.html](doc/en/readme.html).

## What it does

### Speech verbosity and formatting

ClassicSpeech can format selected NVDA object-speech details as semantic tokens, including name, role, value, state, position, description, hotkey, and tooltip. The **Spoken object details** checklist uses native NVDA checkbox announcements. Tooltip timing is intentionally unchanged because current speech routes cannot provide reliable full-token timing.

Position announcements are separate from the Position token and are set per verbosity profile:

| Profile | Default position behavior |
| --- | --- |
| Beginner | Announce on every move |
| Intermediate | Announce only the first item in a container |
| Advanced | Off |

The Intermediate profile leaves Description and Hotkey off by default. You can change these choices in **General Settings → Verbosity**.

**Read edit field contents when focused**, also in **General Settings → Verbosity**, is on for every profile by default. Moving to an edit field then speaks its current line, or "blank" when it is empty, as NVDA does natively. Clear it to hear only selected text, which was the behavior before 1.02.

### Voice Profiles

Current Voice Profile categories are:

- **Focus and navigation**
- **Review and object navigation**
- **Mouse**, for speech from NVDA's mouse tracking when you move a physical mouse or touchpad
- **Keyboard entry**
- **System and notifications** for explicitly scoped NVDA system-origin speech
- **Document and web formatting**, a voice for any item from NVDA's Document Formatting panel (font attributes, specific fonts and sizes, document information, pages and spacing, table information, headings and each heading level, links, lists, landmarks and other elements)

A Voice Profile may select an exposed Voice or Variant and supported synthesizer settings. ClassicSpeech applies a profile only to an owned complete speech sequence, then restores the active synthesizer settings.

**Export voice profiles** saves every synthesizer's profiles in one `.classicspeech-voices` file, and **Import voice profiles** reads one, replacing only the synthesizers and categories it contains.

A document and web formatting voice is used for the announcement and for the text itself, such as the bold words or the heading. An item may also use another installed synthesizer. NVDA loads that synthesizer each time the item is spoken, which adds a delay, so the active synthesizer is the fastest choice.

### Speech and Sound Schemes

**Speech and Sound Schemes** works like the JAWS Speech and Sounds Manager. Every NVDA object type and state, unknown objects, unlabeled graphics, window classes you add, and every document formatting and web element option can have:

- a WAV sound, played in addition to the announcement or instead of it;
- a custom voice.

Items are grouped by category, and the dialog has a search box and a filter that shows only the items you changed. Each item's name in the tree says what is set. You can keep several named schemes and switch between them. Sounds and voices apply to focus changes, object navigation, the review cursor, say all, browse mode, and the physical mouse. An item without a sound or voice keeps NVDA's normal speech.

Each scheme, including Default, is its own folder under `ClassicSpeech\Schemes` in NVDA's user configuration folder (`%APPDATA%\nvda\ClassicSpeech\Schemes` for an installed NVDA). A scheme folder holds `scheme.json` and a `Sounds` folder with copies of the scheme's sounds, and **Open schemes folder** shows the folders in File Explorer. **Export scheme** saves a scheme with its sounds as one `.classicspeech-scheme` file, and **Import scheme** adds such a file as a new scheme. Schemes that earlier versions kept in NVDA's configuration move into folders automatically.

### Web / Browse Mode tools

Web / Browse Mode Settings provide ClassicSpeech's Web, Page Summary, Page Ready, heading-continuity, and supported Microsoft Edge notification options alongside the relevant native Browse Mode settings.

**Audio indication of focus and browse modes** is enabled by default and preserves NVDA's native audio indication. When you clear it, **Browse mode message** and **Focus mode message** become available:

- Their initial wording is NVDA's native text: `Browse mode` and `Focus mode`.
- Each message can be customized independently.
- Clearing a custom message restores the native wording for that mode.

### Conservative number processing

Number Processing is opt-in. It changes only standalone whole-number groups, with or without comma separators. Dates, times, currency, phone numbers, fractions, alphanumeric identifiers, and other combined tokens remain native.

For example, `5'5` remains literal rather than becoming `five'five`.

## Safety boundaries

- ClassicSpeech does **not** automatically change NVDA's selected synthesizer. A formatting or scheme item that you set to another synthesizer loads it only for that item's speech, through NVDA's own configuration-profile mechanism, and then returns to your synthesizer.
- Voice Profiles are stored separately for each synthesizer.
- Reset all Voice Profile overrides clears every ClassicSpeech profile override for the active synthesizer, returning all categories to native NVDA Voice Settings.
- System routing is source-scoped. ClassicSpeech does not route every NVDA message through a System profile.
- Windows can place notifications in Notification Center without sending NVDA a live accessibility event. ClassicSpeech can only route notification speech that NVDA receives.
- ClassicSpeech does not mutate NVDA virtual buffers or replace native Browse Mode presentation.

## Installation and manual testing

The source manifest currently supports NVDA 2025.1 through 2027.1. Download the `.nvda-addon` from the [latest release](https://github.com/joshknnd1982/classicspeech-nvda/releases/latest), open it in Windows Explorer, and accept NVDA's add-on installation prompt. Restart NVDA when prompted.

For a manual development test, deploy only a verified source tree to the scratchpad using the process in the [development workflow](docs/DEVELOPMENT-WORKFLOW.md). Do not edit the scratchpad copy as the source of a change.

## Reporting a problem

For ordinary problems, use the [bug-report template](https://github.com/trssharp/classicspeech-nvda/issues/new?template=bug_report.md). Please include:

1. NVDA version and Windows version;
2. active synthesizer and voice/variant;
3. active ClassicSpeech verbosity profile and Voice Profile category, when relevant;
4. exact steps to reproduce;
5. expected versus actual speech;
6. a relevant NVDA log excerpt with personal data removed.

Do not include passwords, API keys, access tokens, private account data, or unredacted sensitive logs in an issue. See [SUPPORT.md](SUPPORT.md) for support boundaries and [SECURITY.md](SECURITY.md) for security reporting.

## Development and verification

The source is organized as an NVDA global plugin with an `_speech_core` package. Local harness scripts live under `tests/` and are intentionally excluded from release archives.

Run the local harness gate from the active source folder:

```bash
for test in tests/*harness.py; do python "$test"; done
```

GitHub Actions runs on pull requests, pushes to `main`, and manual workflow dispatches. It compiles the source, runs every harness against fresh NVDA source, both the development version and the 2026.3.3 release, runs the voice switching harness against NVDA 2025.1 too, builds a `.nvda-addon` archive, and uploads the archive with its SHA-256 sidecar. CI does not replace live NVDA or synthesizer validation.

See the [development workflow](docs/DEVELOPMENT-WORKFLOW.md), [current status](docs/ROADMAP-STATUS.md), and [versioning guide](docs/VERSIONING.md).

## License

ClassicSpeech is licensed under the **GNU General Public License, version 2 or later** (`GPL-2.0-or-later`). See [LICENSE](LICENSE) and [NOTICE](NOTICE).
# ClassicSpeech for Linda, on Sona Linux

ClassicSpeech gives you control over what the screen reader says, and how. This is the same add-on that runs in NVDA on
Windows. Linda, the screen reader of Sona Linux, is NVDA's own source brought to Linux.

## Put it into Linda

1. Install the package `classicspeech-linda`.
2. Open the applications menu and start "Add ClassicSpeech to Linda". A small window says what was done. Press Enter to close it.
3. Restart Linda: press Linda+Q, choose Restart, and press Enter.

In a terminal, `classicspeech-linda-setup` does the same as the menu entry, and says it there.

After an update of the package, do steps 2 and 3 again. Your settings stay. An add-on belongs to one person, so everybody who
uses the computer does this for themselves.

## Use it

The Linda key is Insert, or Caps Lock where you chose it. The settings are in Linda's menu: press Linda+N, choose Preferences,
and then ClassicSpeech. There you find General Settings, Web / Browse Mode Settings, Voice Profiles, Speech and Sound Schemes,
Check for Updates, and Reset All ClassicSpeech Settings.

- Linda+Tab: say the current object. Twice quickly: spell it and copy it.
- Linda+E: say the default button of the dialog, the one Enter presses.
- Linda+Shift+U: say what is on the web page, such as how many headings and links.
- Shift+F11 and Shift+F12: the previous and the next thing that was said. F12 copies it. Linda+Shift+H opens the whole list.
- Control+Shift+F11 and Control+Shift+F12: the oldest and the newest thing that was said.

The whole user guide is in Linda's add-on store: press Linda+N, choose Tools, then Add-on Store, find ClassicSpeech under
Installed add-ons, press the Applications key, and choose Help.

## Take it out

Start "Add ClassicSpeech to Linda" again, press Tab to come to "Take ClassicSpeech out of Linda", and press Space. It
asks whether you are sure: press Tab to come to "Take it out", and press Space again. Or run
`classicspeech-linda-setup --remove`. Then restart Linda.

As on Windows, Linda then puts back the settings of hers that ClassicSpeech changed, and deletes ClassicSpeech's own settings,
voice profiles and schemes. To keep your schemes and voice profiles, export them in ClassicSpeech first.

A ClassicSpeech that you put into Linda in another way is not touched without asking. If you say yes, the copy that was there is
kept in another folder, and the message says where.

## Where the settings are

Everything is in the folder `~/.config/linda/ClassicSpeech`. The files, their names and their form are the same as in the
folder `%APPDATA%\nvda\ClassicSpeech` on Windows, so you can copy the whole folder from one to the other. Close the screen
reader first.

- `settings.ini` holds every setting of ClassicSpeech, the voice profiles, and which scheme is active.
- `Schemes` has a folder for each scheme. In it, `scheme.json` says which item has which sound and voice, and the folder `Sounds`
  has the sounds, as WAV files.
- `nvda-settings-backup.json` lists the settings of Linda's own that ClassicSpeech changed, and what they were before.

A scheme you export is one file that ends in `.classicspeech-scheme`. Voice profiles are one file that ends in
`.classicspeech-voices`. Both can go from Linux to Windows and back.

A voice in a profile or a scheme works where the screen reader has the same synthesizer and the same voice. Linda comes with eSpeak
NG and OpenEVV. A voice for another synthesizer is kept in the file, and is not used here.

## What works in another way on Linux

- **Default button.** ClassicSpeech asks the program itself. Programs made with GTK 3 and Qt tell it, and so do web forms.
  Programs made with GTK 4, such as many of the GNOME desktop, never tell it. Then ClassicSpeech looks at the colours of the
  buttons on the screen, and says "by appearance". That was tested in an X11 session, such as Sona's MATE desktop. It is made for
  KDE too, but was not tested there. Other Wayland desktops do not let it look.
- **Window class.** On Linux this is the name the desktop knows a program by, such as firefox. All windows of a program have the
  same one.
- **Microsoft Edge.** Edge for Linux sends the words of its notifications without their kind. Only "Page loading" can be told
  apart, so only that one follows the list in the settings. Linda says all others as she does without ClassicSpeech.
- **System and notifications voice.** It speaks the desktop's notifications, and that the screen was locked or unlocked. The name
  of the workspace you go to has the voice for focus and navigation.
- **Files.** What ClassicSpeech does in the list of files of File Explorer, it does in the desktop's file manager.
- **Date order.** "Use the computer's language settings for date format" takes the place of "Use Windows locale for date format".
- **Updates.** Check for Updates tells you about a new version and what is new in it. It does not install anything, because
  ClassicSpeech comes as a package here. Update the package, and then do steps 2 and 3 from above.

The part for Microsoft Outlook has nothing to do on Linux, because there is no Outlook for Linux.

## What was tested, and what was not

Every page of the settings was gone through by keyboard in a real Linda on a desktop without a screen, and what she said was
written down. So were buttons, check boxes, lists, edit fields, menus, links and headings in a GTK program and on a web page in
Firefox, with several settings. The checks of the project itself all run on Linux too, with the source of NVDA and of Linda.

Not tested: a computer with real loudspeakers, a braille display, the real Microsoft Edge, the look of buttons on the KDE desktop,
and synthesizers that do not come with Linda.

## Who made it

ClassicSpeech was written by Tim and Calli: https://github.com/trssharp/classicspeech-nvda. This is Josh Kennedy's version of it,
https://github.com/joshknnd1982/classicspeech-nvda, who also brought it to Linda. It is free software under the GNU General Public
License, version 2 or later.

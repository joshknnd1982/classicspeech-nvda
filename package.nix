# ClassicSpeech for Linda, the screen reader of Sona Linux (NixOS), which is
# NVDA's own source brought to Linux.
#
#   share/linda/addons/ClassicSpeech   the add-on, as Linda wants it
#   bin/classicspeech-linda-setup      puts it into the add-ons of the person
#                                      who runs it, updates it, or takes it out
#
#   pkgs.callPackage ./package.nix { }
{
  lib,
  stdenvNoCC,
  copyDesktopItems,
  desktop-file-utils,
  gobject-introspection,
  gtk3,
  makeDesktopItem,
  python3,
  wrapGAppsHook3,
}:

let
  # The release the add-on is packaged as: scripts/package_addon.py names its notes.
  version = builtins.head (
    builtins.match ".*\nRELEASE_NOTES = \"RELEASE-([0-9.]+)[.]md\"\n.*" (
      builtins.readFile ./scripts/package_addon.py
    )
  );
in
stdenvNoCC.mkDerivation {
  pname = "classicspeech-linda";
  inherit version;

  src = lib.fileset.toSource {
    root = ./.;
    fileset = lib.fileset.unions [
      ./LICENSE
      ./_speech_core
      ./appModules
      ./classicSpeech.py
      ./doc
      ./docs
      ./installTasks.py
      ./linux
      ./locale
      ./manifest.ini
      ./scripts
    ];
  };

  strictDeps = true;
  nativeBuildInputs = [
    copyDesktopItems
    desktop-file-utils
    gobject-introspection
    python3
    wrapGAppsHook3
  ];
  buildInputs = [
    gtk3
    (python3.withPackages (packages: [ packages.pygobject3 ]))
  ];

  dontConfigure = true;
  dontBuild = true;

  desktopItems = [
    (makeDesktopItem {
      name = "classicspeech-linda-setup";
      desktopName = "Add ClassicSpeech to Linda";
      comment = "Puts the add-on ClassicSpeech into the screen reader Linda, or updates it";
      exec = "classicspeech-linda-setup --window";
      icon = "preferences-desktop-accessibility";
      categories = [
        "Utility"
        "Accessibility"
      ];
    })
  ];

  facts = builtins.toJSON {
    addon = "ClassicSpeech";
    title = "ClassicSpeech";
    command = "classicspeech-linda-setup";
    inherit version;
    source = "@out@/share/linda/addons/ClassicSpeech";
    after = "Its settings are in Linda's menu: press Linda+N, then choose Preferences, then ClassicSpeech.";
    kept = "";
    gone = "Linda then puts back the settings of hers that ClassicSpeech changed, and deletes ClassicSpeech's own settings, voice profiles and schemes. To keep them, export them in ClassicSpeech first. If you change your mind, put ClassicSpeech into Linda again before Linda starts the next time.";
    ask = "Take ClassicSpeech out of Linda? When Linda starts the next time, she then deletes ClassicSpeech's settings, voice profiles and schemes. To keep them, export them in ClassicSpeech first.";
  };
  passAsFile = [ "facts" ];

  installPhase = ''
    runHook preInstall
    mkdir -p $out/bin $out/share/linda/addons $out/share/linda/setup $out/share/doc/classicspeech
    python3 linux/make_addon.py $out/share/linda/addons/ClassicSpeech
    substitute "$factsPath" $out/share/linda/setup/classicspeech.json --subst-var out
    substitute linux/linda_setup.py $out/bin/classicspeech-linda-setup \
      --replace-fail '@facts@' "$out/share/linda/setup/classicspeech.json"
    chmod 755 $out/bin/classicspeech-linda-setup
    cp LICENSE linux/README.md $out/share/doc/classicspeech/
    runHook postInstall
  '';

  doInstallCheck = true;
  installCheckPhase = ''
    runHook preInstallCheck
    python3 linux/tests/test_setup.py $out classicspeech-linda-setup
    desktop-file-validate $out/share/applications/*.desktop
    runHook postInstallCheck
  '';

  meta = {
    description = "Add-on for the screen reader Linda: choose how much it says, with voice profiles, page summaries, and speech and sound schemes";
    longDescription = ''
      ClassicSpeech gives you control over what Linda says and how. Verbosity
      profiles choose which details of a button, list or link you hear, and in
      which order. Voice profiles give the mouse, typing, system messages and
      formatted text voices of their own. Speech and sound schemes put a sound or
      a voice on any kind of object, state or formatting. There are page
      summaries and web settings, number and date reading, a speech history, and
      a key that names the default button of a dialog.

      ClassicSpeech was written for NVDA by Tim and Calli. This is Josh Kennedy's
      version of it. The command classicspeech-linda-setup, or the menu entry "Add
      ClassicSpeech to Linda", puts it into the add-ons of the person who runs it.
    '';
    homepage = "https://github.com/joshknnd1982/classicspeech-nvda";
    changelog = "https://github.com/joshknnd1982/classicspeech-nvda/releases";
    license = lib.licenses.gpl2Plus;
    platforms = [ "x86_64-linux" ];
    mainProgram = "classicspeech-linda-setup";
  };
}

# OBS Access Plus

* Author: Muhammad Furqan
* NVDA compatibility: 2024.1 and later
* Tested with: OBS Studio 33 and NVDA 2026.1
* Source code: [github.com/mfurqanptv-spec/OBS-Access-Plus](https://github.com/mfurqanptv-spec/OBS-Access-Plus)

OBS Access Plus makes OBS Studio usable with NVDA:

* it announces streaming, recording, scene and mute changes as they happen, even while you work in another program;
* it gives keyboard commands for streaming, recording, scenes and every audio source;
* it makes YouTube broadcasts possible to create, schedule and choose by keyboard;
* it names hundreds of controls that OBS leaves unlabeled or labels wrongly;
* it explains Settings in plain words: what a bitrate, encoder, keyframe interval or stream delay is, and what to choose;
* the mixer volume can be changed in whole decibels, and NVDA says the new level;
* one key gathers everything needed for a bug report.

All commands use the NVDA key, so they never clash with OBS's own hotkeys or with typing.

## Getting started

The add-on works with OBS's default layout. These docks must be visible (turn them on from the Docks menu): Scenes, Sources, Audio Mixer and Controls.

When OBS opens, the focus is put on the Scenes list.

### Live announcements (OBS WebSocket)

OBS has a built-in WebSocket server. When it is on, the add-on connects to it by itself, with the port and password that OBS already stores. Nothing has to be typed in the add-on.

The server is off in OBS by default. The add-on offers to turn it on:

* When the add-on is installed, it asks. If you say yes, it turns on only that setting, in OBS's own settings file (`%APPDATA%\obs-studio\plugin_config\obs-websocket\config.json`). The password and all other settings stay as they are. If OBS has never made that file, the add-on creates it with a new random password. If OBS is open at that moment, close it and open it again.
* In OBS, if the server is still off, the add-on asks once when OBS opens. You can tell it not to ask again. NVDA+Control+W asks again at any time. OBS reads the file when it starts, so close OBS and open it again afterwards.

You can also turn it on yourself: Tools menu, WebSocket Server Settings, check "Enable WebSocket server", OK.

With the server on, NVDA announces, even while you are in another program:

* streaming started, stopped, disconnected, reconnecting and reconnected;
* recording started, stopped, paused and resumed;
* the scene changed;
* an audio source was muted or unmuted;
* the replay buffer and the virtual camera started or stopped.

Without the server, the commands still work, except scene switching. Times and status are then read from the OBS status bar.

## Commands

All commands use the NVDA key. They follow one pattern:

* NVDA+Control with a letter tells you something;
* NVDA+Control+Shift with the same letter does it;
* NVDA+Shift with a number moves to a part of the window.

The keys were checked against NVDA's own commands and common add-ons (for example Instant Translate and NVDA's Remote Access) so that they don't clash. Alt is not used, because Alt opens OBS's menu bar when it is released.

All of them can be changed in NVDA's Input Gestures dialog, category "OBS Access Plus" (open it while OBS is in front).

### Streaming and recording

| Hear | Do | What |
| --- | --- | --- |
| NVDA+Control+L | NVDA+Control+Shift+L | Live: stream status, time and dropped frames / start or stop streaming |
| NVDA+Control+E | NVDA+Control+Shift+E | Recording: status and time / start or stop recording |
| | NVDA+Control+Shift+K | Pause or resume the recording |
| NVDA+Control+H | | Health: CPU usage, frame rate and skipped frames |
| NVDA+Control+W | | WebSocket connection; offers to turn the server on if it is off |

### Scenes, audio and windows

| Command | Action |
| --- | --- |
| NVDA+Shift+1 | Scenes list |
| NVDA+Shift+2 | Sources list |
| NVDA+Shift+3 | Controls dock |
| NVDA+Shift+4 | Audio Mixer (first volume slider) |
| NVDA+Shift+5 | Scene Transitions dock (the transition box) |
| NVDA+Shift+6 | Preview |
| NVDA+Control+Shift+N | Next scene (needs the WebSocket server) |
| NVDA+Control+Shift+B | Previous ("back") scene |
| NVDA+Control+Shift+T | Studio Mode: transition, the preview scene goes live |
| NVDA+Control+Shift+V | In the Sources list: show or hide the focused source |
| NVDA+Control+1 to 9 | Focus the volume slider of audio source 1 to 9, in the order the mixer shows them |
| NVDA+Control+Shift+1 to 9 | Mute or unmute audio source 1 to 9 |
| NVDA+Control+X | Mixer: every audio source with its volume and whether it is muted |
| NVDA+Control+Shift+O | Open Settings (Options) |
| NVDA+Control+Shift+Y | Open the YouTube Manage Broadcast dialog |
| NVDA+Control+Shift+D | Turn the add-on's help for controls (see below) on or off |
| NVDA+Control+Shift+I | Copy details for a bug report; press twice to open the report page (see below) |

These commands work in the OBS main window; elsewhere NVDA says so.

### Changing the volume

OBS's volume sliders ignore Up and Down arrows, and their other keys move the volume by a few hundredths of a decibel, too little to hear. They also don't tell NVDA the new value.

On a volume slider (NVDA+Control+1 to 9 takes you there), with the WebSocket server on:

* Up and Right arrows raise the volume by 1 dB, Down and Left arrows lower it by 1 dB;
* Page Up and Page Down change it by 5 dB;
* NVDA says the new level, for example "-6.0 dB". The top is 0 dB (the source's full level); below -60 dB comes silence, "-inf dB".

Without the server, the keys do what OBS does, and NVDA still says the level.

### The Audio Mixer and Tab

In the Audio Mixer, Tab moves through each source's name, volume slider, mute and monitoring buttons, then the mixer's toolbar, and then on to the Scenes list instead of looping inside the mixer.

### Scenes and sources

With the WebSocket server on:

* In the Sources list, NVDA says when a source is hidden or locked, for example "Window Capture, hidden". OBS shows this only as eye and lock icons, which can't be reached with the keyboard. NVDA+Control+Shift+V shows or hides the focused source.
* NVDA says when a source is added, removed, shown or hidden, even by a hotkey or another program. After Add Source, the focus moves to the new source, which OBS selects but doesn't focus.
* Moving a source with Control+Up or Control+Down (OBS's own keys; Control+Home and Control+End move it to the top or bottom) says its new place, for example "2 of 3".
* In Studio Mode, the Scenes list says which scene is live and which is in the preview, for example "Intro, preview". Arrowing through the list only changes the preview; NVDA+Control+Shift+T does the transition and NVDA says the scene that went live. NVDA says when Studio Mode is turned on or off.
* An empty Sources list says how to add a source.

F2 renames the focused scene or source; the box says "Rename scene" or "Rename source". Delete removes it, after OBS asks.

The Add Source dialog (Applications key in the Sources list, then Add Source) explains its parts: first the kind of source, then, with Tab, the sources of that kind you already have (check one and press Add existing to reuse it), then the button that adds a new one. The new source's Properties open straight away.

## The Settings window

| Command | Action |
| --- | --- |
| Enter | OK: save and close (OBS's own) |
| Escape | Cancel: close without saving (OBS's own) |
| NVDA+Control+Shift+A | Apply: save and keep Settings open. If nothing has changed, NVDA says so. |

### Help for controls

On the Stream, Output, Video, Audio, Advanced and General pages, NVDA reads a short explanation after a control, for example on Video Bitrate: "How much video data is sent each second, in kilobits. Higher looks better but needs a faster upload..." This includes the encoder settings of the Output page in Advanced mode (rate control, bitrate, keyframe interval, preset, profile, look-ahead, B-frames...). The Stream Key field reminds you to keep the key secret.

A few main-window controls have help too: the volume sliders, the transition box and duration, and the Preview.

The help is read where NVDA reads object descriptions (the "Report object descriptions" option in NVDA's Object Presentation settings). NVDA+Control+Shift+D turns the add-on's help off and on; the choice is remembered.

## YouTube broadcasts

Open the dialog with NVDA+Control+Shift+Y, or with the Manage Broadcast button.

### Creating or scheduling a broadcast

The Create and Schedule buttons stay unavailable, so Tab skips them, until:

* the Title is filled in, and
* "Is this video made for kids?" is answered with one of its two radio buttons.

To schedule, check "Schedule for later". The "Scheduled date and time" box comes after the Auto-start and Auto-stop check boxes. In it:

* Tab and Shift+Tab move to the next or previous part, and NVDA says it, for example "month, 12" or "hour, 10". After the last part, Tab leaves the box.
* Left and Right arrows move one character, and NVDA says the part the cursor is in.
* Up and Down arrows change that part, and NVDA says the new value.

The parts follow your Windows date and time format.

NVDA+Control+Shift+Enter, anywhere in the dialog, presses the Create, Schedule or Select button. If the button is unavailable, NVDA says what is still missing.

### Choosing an existing broadcast

The list in the "Select Existing Broadcast" tab cannot be reached with Tab. In that tab:

* NVDA+Control+Shift+N and NVDA+Control+Shift+B choose the next or previous broadcast (the same keys that switch scenes in the main window). NVDA reads its title and time, for example "2 of 3".
* Then press NVDA+Control+Shift+Enter to select it.

To delete or reschedule a broadcast, use YouTube Studio; OBS cannot do it.

## Controls the add-on names

OBS leaves many controls without a name, or gives them the name of their group instead of their own label. The add-on fixes these:

* Main window: the Scenes and Sources lists, the Preview, the Audio Mixer, the monitoring button beside each mute button, the mixer toolbar's layout button, the preview scaling box, and the menu names (File, Edit, View...), which NVDA otherwise cuts off when a menu opens.
* Settings: the four check boxes OBS calls only "Enable" (now "Enable stream delay", "Automatically reconnect", "Enable source snapping" and "Enable system tray icon"); the list of pages; the area of each page ("General page", "Stream page"...); Update Channel, Font Size, Service, Server, Video Encoder, Maximum Replay Time, FPS, Common FPS Values, Stream Delay Duration, Hotkey Focus Behavior; and the text box inside every number field. Opening Settings no longer reads stray labels as the dialog's text.
* Settings, Audio page: each push-to-mute and push-to-talk control says its source, for example "Mic/Aux: Enable Push-to-talk". In OBS's Tab order this section comes after the OK, Cancel and Apply buttons; it is named "Audio page hotkeys".
* Settings, Hotkeys page: every hotkey box is named after its action, for example "Start Streaming hotkey", and its four buttons say what they do.
* Properties of any source: fields without a name take the label written before them; the number box beside a slider takes the slider's label; color and font buttons say what they set and the current value, for example "Color Add: Select color, #000000".
* Sliders in source and filter properties (Gain, Threshold, Opacity...) say their real value, for example "0.10", not OBS's internal step number ("300").
* Filters: the lists take OBS's own labels (Audio Filters, Audio/Video Filters, Effect Filters); each filter in them says its name ("Gain", or "Gain, off"), which OBS leaves out (this needs the WebSocket server); each filter's on/off check box says "Gain enabled"; the Add, Remove, Move Up and Move Down buttons say which list they belong to, for example "Effect Filters: Add"; and the settings area is named "Filter settings".
* Color dialog: the Hue and saturation area and the Brightness bar (both mouse only) are named, and the HTML box explains how to type a color such as #ff0000. Filters, Properties and the color dialog no longer read stray labels when they open.
* Advanced Audio Properties: the track boxes say their source, for example "Track 1 for Mic/Aux"; the area with the sources is named, and the dialog no longer reads every column title when it opens.
* Studio Mode: the gear button beside Transition ("Transition options"), the + button for quick transitions and the T-Bar.
* Buttons and boxes no longer end with "Enter" or "Down", which Qt reports as if it were a shortcut.
* Tools: the Output Timer boxes, and Server Port and Server Password in WebSocket Server Settings.
* YouTube dialog: the scheduled date and time box, the thumbnail button, and its two scrolling areas.

Not fixable from an add-on: Tools, Automatic Scene Switcher and Captions show no controls at all to screen readers.

## Context menus

To open the context menu of the Scenes list, the Sources list or an audio source, focus it and press the Applications key or Shift+F10.

In the Sources context menu, and in the Edit menu, OBS hides several items from screen readers, among them Copy, Paste, Order and Transform. Arrowing onto them is silent; it is not the add-on. Use their keys instead: Control+C and Control+V to copy and paste a source, Control+Up, Control+Down, Control+Home and Control+End to move it, F2 to rename, Delete to remove.

## Reporting a problem

1. In OBS, put the focus where the problem happens.
2. Press NVDA+Control+Shift+I. The details are copied to the clipboard: the versions of the add-on, NVDA, OBS and Windows; whether the WebSocket is connected; the focused control and the controls around it; and the add-on's recent errors from the NVDA log.
3. Press it twice quickly instead to also open the add-on's GitHub "new issue" page in your browser, with those details filled in. Describe what happened and send it. A free GitHub account is needed.

The details never include the contents of text fields (so no stream key or password), and your Windows user name is removed from file paths. You can read them before sending: paste them anywhere.

Suggestions are welcome the same way, as a feature request on the GitHub page.

## Credits

The idea for this add-on came from the OBS-Studio add-on by Gerardo Kessler. OBS Access Plus is a separate add-on, written anew.

## License

GNU General Public License, version 2.

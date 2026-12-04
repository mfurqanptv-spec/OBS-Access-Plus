## 1.0.2

Scenes and sources:

* Sources list: NVDA says when a source is hidden or locked, and NVDA+Control+Shift+V shows or hides the focused source.
* NVDA says when a source is added, removed, shown or hidden. After Add Source, the focus moves to the new source.
* Moving a source with Control+Up, Control+Down, Control+Home or Control+End says its new place, for example "2 of 3". Before, NVDA lost track of the focus after a move.
* Studio Mode: the Scenes list says which scene is live and which is in the preview; NVDA+Control+Shift+T does the transition and NVDA says the scene that went live; Studio Mode on and off are announced; the gear, quick-transition and T-Bar controls are named.
* F2: the rename box is named, and after Escape NVDA says the source again instead of "unknown".
* The Add Source dialog explains its parts, and NVDA no longer jumps back to the Sources list as it opens.
* Context menus no longer start with "obs64 window"; when an OBS dialog closes, NVDA says where the focus is.
* An empty Sources list says how to add a source.
* Advanced Audio Properties no longer reads every column title when it opens.
* Buttons and boxes no longer end with "Enter" or "Down".

## 1.0.1

* When OBS opens with a dialog in front, such as its offer to update, the add-on no longer moves the focus to the Scenes list or asks about the WebSocket server over that dialog; it waits until the dialog is closed.

## 1.0.0

First release.

* Live announcements through OBS's WebSocket server: streaming, recording, scene, mute, replay buffer and virtual camera changes, even when OBS is in the background.
* The WebSocket server can be turned on from the add-on: it asks when installed and when OBS opens, and NVDA+Control+W asks again. Only that setting changes in OBS's own settings file.
* Commands, all on the NVDA key (NVDA+Control to hear, NVDA+Control+Shift to do, NVDA+Shift+number to move), checked against NVDA's own keys and common add-ons: start and stop streaming and recording, pause, status reports, CPU and frame rate, focus each dock, focus or mute each audio source, switch scenes, open Settings and the YouTube dialog.
* YouTube: create, schedule and choose existing broadcasts by keyboard; the scheduled date and time box says which part (month, day, hour...) is being edited.
* Audio Mixer: Tab no longer loops inside the mixer.
* Names for controls OBS leaves unlabeled or labels wrongly, in the main window, Settings (every page, including Hotkeys and the Audio page's push-to-talk controls), source Properties, Filters, Advanced Audio Properties, Output Timer, WebSocket settings and the YouTube dialog.
* Menu names are spoken when a menu opens; Settings no longer reads stray labels when it opens.
* Plain-language help for Settings (Stream, Output with its encoder settings, Video, Audio, Advanced and General pages) and a few main-window controls. NVDA+Control+Shift+D turns it off and on.
* Mixer volume sliders: Up, Down, Left and Right change the volume by 1 dB, Page Up and Page Down by 5 dB, and NVDA says the new level. (OBS ignores Up and Down there and its own steps are a few hundredths of a dB.)
* NVDA+Shift+5 and 6 move to the Scene Transitions dock and the Preview.
* NVDA+Control+Shift+A presses Apply in Settings.
* NVDA+Control+Shift+I copies details for a bug report; pressed twice, it opens the GitHub report page with them filled in.
* The four Settings check boxes OBS calls only "Enable" are named after what they turn on.
* Filters dialog: filters in the lists are named, their on/off check boxes say which filter they belong to, and each list's buttons say which list they act on.
* Source and filter properties: sliders say their real value, the number box beside a slider is named, and color and font buttons say what they set and its value.
* Color dialog: its unnamed parts are named and the HTML box explains how to type a color.

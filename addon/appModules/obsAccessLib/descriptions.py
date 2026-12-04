# -*- coding: utf-8 -*-
# OBS Access Plus, an NVDA add-on for OBS Studio
# Copyright (C) 2026 Muhammad Furqan
# This file is covered by the GNU General Public License.
#
# Short, plain-language help that NVDA reads after a control's name (as its description).
# Settings controls are found by their label, as OBS 33 shows it in English;
# a few others by the end of their AutomationId.

import addonHandler

addonHandler.initTranslation()

def _settings():
	return {
		# ----- General -----
		"language": _("The language of OBS's menus and settings. OBS must be restarted for a change to take effect."),
		"update channel": _("Stable is right for most people. Beta gives test versions early, and they can have bugs."),
		"automatically check for updates on startup": _("OBS looks for a new version each time it opens and asks before installing it."),
		"open stats dialog on startup": _("Opens the Stats window, with CPU use and dropped frames, each time OBS starts."),
		"hide obs windows from screen capture": _("OBS's own windows are left out of display and window captures, so viewers don't see them."),
		"show active outputs warning on exit": _("Asks before OBS closes while you are streaming or recording."),
		"automatically record when streaming": _("Starts a recording whenever you start streaming, so you keep a copy of each stream."),
		"keep recording when stream stops": _("The recording goes on after the stream ends; stop it yourself."),
		"automatically start replay buffer when streaming": _("Starts the replay buffer whenever you start streaming."),
		"keep replay buffer active when stream stops": _("The replay buffer goes on after the stream ends."),
		"enable source snapping": _("Sources stick to edges and centers when you move them on the canvas with the mouse."),
		"enable system tray icon": _("Shows an OBS icon in the notification area, with commands to start and stop streaming and recording."),
		"minimize to system tray when started": _("OBS opens hidden in the notification area instead of as a window."),
		"always minimize to system tray instead of task bar": _("Minimizing OBS hides it in the notification area; it then leaves the Alt+Tab list."),
		"transition to scene when double-clicked": _("Only matters in Studio Mode: double-clicking a scene sends it live."),
		# ----- Stream -----
		"service": _("Where you stream to, such as YouTube or Twitch. Choose Custom when you were given a server address."),
		"server": _("The server OBS sends your stream to. Auto, or the one nearest to you, is usually best."),
		"stream key": _("The secret code that connects OBS to your channel. Anyone who has it can stream to your channel: never share it or show it on screen."),
		"ignore streaming service setting recommendations": _("When unchecked, OBS keeps bitrate and resolution within what the service allows. Leave it unchecked."),
		"enable bandwidth test mode": _("Sends a stream that viewers can't see, to test your connection."),
		"use authentication": _("For a custom server that asks for a user name and password."),
		# ----- Output -----
		"output mode": _("Simple shows the common settings. Advanced shows everything, with separate settings for streaming and recording."),
		"video bitrate": _("How much video data is sent each second, in kilobits. Higher looks better but needs a faster upload. For 1080p at 30 frames, about 4500 to 6000; stay well below your upload speed."),
		"audio bitrate": _("Audio quality, in kilobits per second. 160 suits speech and most streams; 320 is for music."),
		"video encoder": _("What compresses the video. Hardware encoders (NVIDIA NVENC, AMD, Intel QuickSync) use the graphics card and leave the processor free; x264 uses the processor."),
		"encoder": _("What compresses the video. Hardware encoders (NVIDIA NVENC, AMD, Intel QuickSync) use the graphics card and leave the processor free; x264 uses the processor."),
		"audio encoder": _("AAC works with every service. Opus is more efficient, but not every service accepts it."),
		"recording path": _("The folder recordings are saved in."),
		"recording quality": _("Same as stream reuses the stream's encoding. The higher qualities give much bigger files."),
		"recording format": _("The type of the recording file. MKV and the hybrid formats survive a crash or power cut; a plain MP4 or MOV can be lost if OBS stops suddenly. File menu, Remux Recordings, turns MKV into MP4."),
		"enable replay buffer": _("Keeps the last seconds of video in memory, so you can save a moment after it happened with the Save Replay hotkey or button."),
		"maximum replay time": _("How many seconds the replay buffer keeps."),
		"maximum memory": _("The most memory the replay buffer may use, in megabytes."),
		"enable custom encoder settings (advanced)": _("Lets you type options for the encoder. Leave it unchecked unless you know them."),
		"encoder preset": _("Faster presets use less processor, but look worse at the same bitrate."),
		"audio track": _("Which audio track goes into the stream or recording. Advanced Audio Properties decides which sources go to which track."),
		"rescale output": _("Streams or records at a different size than the output resolution on the Video page."),
		"recording type": _("Standard is right for most people. Custom Output (FFmpeg) is for experts."),
		"type": _("Standard is right for most people. Custom Output (FFmpeg) is for experts."),
		"filename formatting": _("How recording files are named. Codes that start with % are replaced by the date and time."),
		"overwrite if file exists": _("A new recording replaces a file with the same name instead of getting a new name."),
		"generate file name without space": _("Recording file names use underscores instead of spaces."),
		"automatic file splitting": _("Starts a new file after a set time or size, so a long recording is saved in parts."),
		"custom muxer settings": _("Extra options for the recording file, for experts. Leave it empty."),
		"replay buffer filename prefix": _("Text at the start of each saved replay's file name."),
		# Encoder properties (Output page, Advanced mode, and the simple-mode encoder settings)
		"rate control": _("How the bitrate is managed. CBR, constant bitrate, is what streaming services expect. VBR, CQP or CRF suit recordings."),
		"bitrate": _("Video kilobits per second. Higher looks better but needs a faster upload."),
		"max bitrate": _("With variable bitrate, the highest the bitrate may go."),
		"maximum bitrate (0 = level limit)": _("With variable bitrate, the highest the bitrate may go."),
		"keyframe interval (0=auto)": _("Seconds between full pictures in the video. Most streaming services want 2."),
		"keyframe interval (seconds, 0 = auto)": _("Seconds between full pictures in the video. Most streaming services want 2."),
		"cpu usage preset (higher = less cpu)": _("Faster presets use less processor but look worse. Veryfast is the default; slower presets can make OBS skip frames."),
		"preset": _("Speed against quality. Slower presets look better and use more of the graphics card or processor."),
		"profile": _("The video's compatibility level. High suits streaming; change it only if your service asks."),
		"tune": _("Adjusts x264 for one kind of video. Usually leave it at none."),
		"tuning": _("High Quality suits most streams. Low Latency cuts delay at some cost in quality."),
		"multipass mode": _("Two passes look better and use more of the graphics card."),
		"look-ahead": _("The encoder looks at the next frames to spend bitrate better. It uses more of the graphics card."),
		"psycho visual tuning": _("Spends bitrate where the eye notices it most. Usually leave it checked."),
		"adaptive quantization": _("Spends bitrate where the eye notices it most. Usually leave it checked."),
		"b-frames": _("Frames built from the ones before and after them; they save bitrate. 2 is common."),
		"max b-frames": _("Frames built from the ones before and after them; they save bitrate. 2 is common."),
		"crf": _("Quality level. Lower numbers look better and make bigger files; 18 to 23 is common."),
		"cq level": _("Quality level. Lower numbers look better and make bigger files."),
		"target quality": _("Quality level. Lower numbers look better and make bigger files."),
		"use custom buffer size": _("Leave it unchecked; OBS sets the buffer from the bitrate."),
		"x264 options (separated by space)": _("Extra options for experts. Leave it empty."),
		"custom encoder options": _("Extra options for experts. Leave it empty."),
		# ----- Video -----
		"base (canvas) resolution": _("The size of the canvas your sources are arranged on. Usually your screen's size."),
		"output (scaled) resolution": _("The size viewers and recordings get. Lower than the canvas lightens the load and needs less bitrate; 1280x720 and 1920x1080 are common."),
		"downscale filter": _("How the picture is shrunk to the output size. Bicubic is a good balance; Lanczos is sharper and uses more of the graphics card."),
		"fps": _("How frames per second are chosen. Common FPS Values is the simplest."),
		"common fps values": _("Frames per second. 30 is fine for most streams; 60 is smoother for games but needs about twice the bitrate."),
		"integer fps value": _("Frames per second, as a whole number."),
		# ----- Audio -----
		"sample rate": _("48 kHz is the standard for video. OBS must be restarted for a change to take effect."),
		"channels": _("Stereo suits nearly everyone. OBS must be restarted for a change to take effect."),
		"desktop audio": _("The output device whose sound is captured as Desktop Audio: what the computer plays. Your screen reader can be heard by viewers if it uses this device."),
		"mic/auxiliary audio": _("The microphone captured as Mic/Aux."),
		"enable push-to-talk": _("The source stays muted until you hold its push-to-talk hotkey, set on the Hotkeys page."),
		"enable push-to-mute": _("The source is muted while you hold its push-to-mute hotkey, set on the Hotkeys page."),
		"push-to-talk delay": _("How long, in milliseconds, the source stays on after you let go of the key."),
		"push-to-mute delay": _("How long, in milliseconds, the source stays muted after you let go of the key."),
		"monitoring device": _("The device you hear monitored sources on, usually your headphones."),
		"disable windows audio ducking": _("Windows may turn other sounds down, your screen reader included, while OBS uses the microphone. Checking this stops that."),
		# ----- Advanced -----
		"process priority": _("How much Windows favors OBS. Above Normal can help when frames are skipped; High can slow other programs, your screen reader included."),
		"renderer": _("Direct3D 11 is best on Windows."),
		"color format": _("NV12 is right for streaming and most recordings."),
		"color space": _("Rec. 709 suits nearly everything."),
		"color range": _("Limited suits streaming and video players. Full can look washed out elsewhere."),
		"enable stream delay": _("Viewers see the stream some seconds late, for example so players can't watch your screen to cheat. Chat replies are delayed too."),
		"stream delay duration": _("How many seconds late viewers see the stream."),
		"preserve cutoff point (increase delay) when reconnecting": _("After a reconnect, viewers miss nothing; the delay grows instead."),
		"automatically reconnect": _("If the connection drops, OBS tries to reconnect by itself."),
		"retry delay": _("Seconds to wait before each reconnect attempt."),
		"maximum retries": _("How many times OBS tries to reconnect before it gives up."),
		"dynamically change bitrate to manage congestion": _("When the connection struggles, OBS lowers the bitrate for a while instead of dropping frames."),
		"dynamically change bitrate to manage congestion (beta)": _("When the connection struggles, OBS lowers the bitrate for a while instead of dropping frames."),
		"bind to ip": _("Which network connection streams. Default lets Windows choose."),
		"enable network optimizations": _("For experts. Leave it as it is unless you have connection problems."),
		"enable tcp pacing": _("For experts. Leave it as it is unless you have connection problems."),
		"hotkey focus behavior": _("Whether OBS's own hotkeys work while OBS is in front, only while it is behind other windows, or always."),
	}


def _byId():
	return (
		# Main window
		(".volMeterFrame.VolumeSlider", _("Up and Down arrows change the volume by 1 dB, Page Up and Page Down by 5 dB. This needs the WebSocket server; without it, OBS's own steps are tiny.")),
		(".previewContainer.preview", _("Shows the scene being edited. With a source selected, arrow keys move it on the canvas.")),
		(".transitionsFrame.transitions", _("The effect used when switching scenes, such as Fade or Cut.")),
		(".transitionsFrame.transitionDuration", _("How long the transition takes, in milliseconds.")),
		# Add Source dialog
		(".selectTypeFrame.sourceTypeList", _("Choose the kind of source. Then press Tab: first come the sources of this kind you already have, then the button to add a new one.")),
		(".existingListFrame.SourceSelectButton", _("A source you already have. Check it, then press Add existing to use the same source in this scene too.")),
		(".selectSourceFrame.createNewSource", _("Makes a new source of this kind and opens its properties. To give it another name later, press F2 on it in the Sources list.")),
		(".addExistingContainer.addExistingButton", _("Adds the checked sources to the current scene.")),
		(".footer.sourceVisible", _("When off, the source is added hidden. Show it later from the Sources list with NVDA+Control+Shift+V.")),
		# Qt's color dialog
		(".qt_colorname_lineedit", _("Type the color as # and six hex digits: red, green, blue. For example #ff0000 is red, #ffffff white, #000000 black.")),
		(".QtPrivate::QColorPicker", _("Mouse only. Use the HTML box or the Red, Green and Blue boxes instead.")),
		(".QtPrivate::QColorLuminancePicker", _("Mouse only. Use the HTML box or the Red, Green and Blue boxes instead.")),
		(".previewXContainer.previewScalingMode", _("How the preview is fitted into the window. It does not change the stream.")),
	)


# Prefixes for labels with a variable end, such as "Automatically remux to MP4".
def _prefixes():
	return (
		("automatically remux to", _("After recording stops, OBS copies the MKV file to the named format, so it opens in more programs.")),
	)


_cache = {}


def _key(name):
	return " ".join(name.replace("&", "").split()).rstrip(":").strip().lower()


def forSettings(name):
	"""Help for a Settings control with this label, or None."""
	if not name:
		return None
	if "settings" not in _cache:
		_cache["settings"] = _settings()
		_cache["prefixes"] = _prefixes()
	key = _key(name)
	text = _cache["settings"].get(key)
	if text is None and ": " in key:
		# "Mic/Aux: Enable Push-to-talk" (named by this add-on): look up the part after the source.
		text = _cache["settings"].get(key.rsplit(": ", 1)[1])
	if text is None:
		for prefix, help in _cache["prefixes"]:
			if key.startswith(prefix):
				return help
	return text


def forId(aid):
	"""Help for a control outside Settings, by the end of its AutomationId, or None."""
	if "byId" not in _cache:
		_cache["byId"] = _byId()
	for suffix, text in _cache["byId"]:
		if aid.endswith(suffix):
			return text
	return None

# -*- coding: utf-8 -*-
# OBS Access Plus, an NVDA add-on for OBS Studio
# Copyright (C) 2026 Muhammad Furqan
# This file is covered by the GNU General Public License.

import ctypes
import os
import re
import time

import addonHandler
import api
import appModuleHandler
import config
import controlTypes
import core
import eventHandler
import queueHandler
import scriptHandler
import speech
import ui
import gui
import keyboardHandler
import wx
import UIAHandler
import winUser
from NVDAObjects.UIA import UIA
from logHandler import log
from scriptHandler import script

from .obsAccessLib import descriptions, obsws, wsConfig
from .obsAccessLib.connection import Connection

addonHandler.initTranslation()

# UI Automation constants (also exported by UIAHandler, kept here as a fallback)
UIA_AutomationIdPropertyId = getattr(UIAHandler, "UIA_AutomationIdPropertyId", 30011)
UIA_ClassNamePropertyId = getattr(UIAHandler, "UIA_ClassNamePropertyId", 30012)
TreeScope_Descendants = getattr(UIAHandler, "TreeScope_Descendants", 4)
UIA_SelectionItemIsSelectedPropertyId = getattr(UIAHandler, "UIA_SelectionItemIsSelectedPropertyId", 30079)
UIA_ToggleStatePropertyId = getattr(UIAHandler, "UIA_ToggleToggleStatePropertyId", 30086)
UIA_ValueValuePropertyId = getattr(UIAHandler, "UIA_ValueValuePropertyId", 30045)

MAIN = "OBSApp.OBSBasic"
YT_DIALOG = "OBSApp.OBSYoutubeActions"
SETTINGS = "OBSApp.OBSBasicSettings"
FILTERS = "OBSApp.OBSBasicFilters"
SOURCE_SELECT = "OBSApp.OBSBasicSourceSelect"
STUDIO_MIDDLE = "OBSApp.OBSBasic.centralwidget.canvasEditor.QWidget."
COLOR_DIALOG = "OBSApp.QColorDialog"
# Filters shown in the Filters dialog's first list (audio filters and the asynchronous video delay);
# every other kind is an effect filter, in the second list.
ASYNC_FILTER_KINDS = {
	"gain_filter", "noise_suppress_filter", "noise_suppress_filter_v2", "noise_gate_filter", "compressor_filter",
	"expander_filter", "upward_compressor_filter", "limiter_filter", "basic_eq_filter", "invert_polarity_filter",
	"vst_filter", "async_delay_filter",
}

# askToEnableWebSocket remembers "Don't ask again" for the offer to turn on OBS's WebSocket server;
# describeControls turns the add-on's help for Settings and other controls on and off.
config.conf.spec["obsAccessPlus"] = {
	"askToEnableWebSocket": "boolean(default=True)",
	"describeControls": "boolean(default=True)",
}
CONTROLS = MAIN + ".controlsDock.OBSBasicControls.controlsFrame."
STATUS = MAIN + ".statusbar.StatusBarWidget."
SCENES_LIST = MAIN + ".scenesDock.dockWidgetContents_2.scenesFrame.scenes"
SOURCES_LIST = MAIN + ".sourcesDock.dockWidgetContents_6.sourcesFrame.sources"
MIXER_DOCK = MAIN + ".mixerDock"
TRANSITIONS = MAIN + ".transitionsDock.dockWidgetContents_5.transitionsFrame.transitions"
TRANSITION_DURATION = MAIN + ".transitionsDock.dockWidgetContents_5.transitionsFrame.transitionDuration"
PREVIEW = MAIN + ".centralwidget.canvasEditor.previewContainer.preview"
# Where people report problems; the add-on's manifest URL is used when there is one.
REPO_URL = "https://github.com/mfurqanptv-spec/OBS-Access-Plus"

R = controlTypes.Role

# Names for OBS controls, found by scanning OBS 33's windows.
# (end of AutomationId, role or None for any, name, replace an existing name too)
# Several of these have a name in OBS that is wrong: Qt takes the group's title instead of the field's label.
NAME_FIXES = (
	# Main window
	# Translators: name of the list of scenes in the main window
	(".scenesFrame.scenes", R.LIST, _("Scenes"), True),
	# Translators: name of the list of sources in the main window
	(".sourcesFrame.sources", R.LIST, _("Sources"), True),
	# Translators: name of the audio mixer area in the main window
	("MixerScrollArea", None, _("Audio Mixer"), True),
	# Translators: name given to the unlabeled Audio Mixer toolbar button that switches between vertical and horizontal sliders
	("mixerDock.AudioMixer.QToolBar.QToolButton", R.BUTTON, _("Switch mixer layout, vertical or horizontal"), False),
	# Translators: name given to the unlabeled button that opens the selected source's properties
	(".contextSubContainer.sourcePropertiesButton", None, _("Source properties"), False),
	# Translators: name given to the unlabeled button that opens the selected source's filters
	(".contextSubContainer.sourceFiltersButton", None, _("Source filters"), False),
	# Translators: name given to the unlabeled preview zoom combo box
	(".previewXContainer.previewScalingMode", None, _("Preview scaling"), False),
	# Translators: name given to the unlabeled preview of the scene being edited
	(".previewContainer.preview", None, _("Preview"), False),
	# YouTube broadcast dialog
	# Translators: name given to the unlabeled thumbnail image in the YouTube broadcast dialog
	(".thumbnailPreview", None, _("Thumbnail preview"), False),
	# Settings
	# Translators: name of the list of pages (General, Stream, Output...) in Settings
	(".OBSBasicSettings.listWidget", R.LIST, _("Settings pages"), True),
	# Translators: a Settings field label, as OBS shows it
	(".updateChannelBox", None, _("Update Channel"), True),
	# Translators: a Settings field label, as OBS shows it
	(".appearanceFontScale", None, _("Font Size"), False),
	# Translators: a Settings field label, as OBS shows it
	(".appearanceFontScaleText", None, _("Font Size"), False),
	# Translators: a Settings field label, as OBS shows it
	(".serviceWidget.service", None, _("Service"), False),
	# Translators: a Settings field label, as OBS shows it
	(".servicePage.server", None, _("Server"), False),
	# Translators: a Settings field label, as OBS shows it
	(".simpleOutStrEncoder", None, _("Video Encoder"), True),
	# Translators: a Settings field label, as OBS shows it
	(".simpleRBSecMax", None, _("Maximum Replay Time"), True),
	# Translators: a Settings field label, as OBS shows it
	(".videoGeneral.fpsType", None, _("FPS"), True),
	# Translators: a Settings field label, as OBS shows it
	(".fpsCommon", None, _("Common FPS Values"), False),
	# Translators: a Settings field label, as OBS shows it
	(".fpsInteger", None, _("Integer FPS Value"), False),
	# Translators: a Settings field label, as OBS shows it
	(".fpsNumerator", None, _("Numerator"), False),
	# Translators: a Settings field label, as OBS shows it
	(".fpsDenominator", None, _("Denominator"), False),
	# Translators: a Settings field label (Advanced page, Stream Delay group)
	(".streamDelaySec", None, _("Stream Delay Duration"), False),
	# Translators: Advanced Audio Properties, the area that lists the audio sources
	("OBSAdvAudio.scrollArea", R.GROUPING, _("Audio sources"), False),
	# Translators: the box for a new name after pressing F2 in the Sources list
	(".SourceTreeItem.QLineEdit", R.EDITABLETEXT, _("Rename source"), False),
	# Translators: the box for a new name after pressing F2 in the Scenes list
	(".scenesFrame.scenes.qt_scrollarea_viewport.QExpandingLineEdit", R.EDITABLETEXT, _("Rename scene"), False),
	# These four check boxes are only called "Enable" in OBS.
	# Translators: Settings check box (Advanced page), called only "Enable" in OBS
	(".streamDelayEnable", R.CHECKBOX, _("Enable stream delay"), True),
	# Translators: Settings check box (Advanced page), called only "Enable" in OBS
	(".reconnectEnable", R.CHECKBOX, _("Automatically reconnect"), True),
	# Translators: Settings check box (General page), called only "Enable" in OBS
	(".snappingEnabled", R.CHECKBOX, _("Enable source snapping"), True),
	# Translators: Settings check box (General page), called only "Enable" in OBS
	(".systemTrayEnabled", R.CHECKBOX, _("Enable system tray icon"), True),
	# Translators: a Settings field label, as OBS shows it
	(".hotkeyFocusType", None, _("Hotkey Focus Behavior"), True),
	# Translators: a Settings field label on the Hotkeys page
	(".hotkeyFilterSearch", None, _("Filter"), False),
	# Translators: a Settings field label on the Hotkeys page
	(".hotkeyFilterInput", None, _("Filter by Hotkey"), False),
	# Translators: the button that clears the hotkey filters
	(".hotkeyFilterReset", None, _("Reset filter"), False),
	# Filters dialog. Its two lists take the label before them ("Audio Filters", "Audio/Video Filters", "Effect Filters").
	# Color dialog (Qt's): the two picking areas have no name
	# Translators: name of the color dialog's area that picks hue and saturation
	(".QtPrivate::QColorPicker", None, _("Hue and saturation area"), False),
	# Translators: name of the color dialog's bar that picks brightness
	(".QtPrivate::QColorLuminancePicker", None, _("Brightness bar"), False),
	# Translators: name of the area that shows the chosen filter's settings in the Filters dialog
	(".rightLayout.propertiesFrame.OBSPropertiesView", R.GROUPING, _("Filter settings"), False),
	# Translators: name of the area that holds a source's settings in its Properties window (and other settings views)
	(".OBSPropertiesView", R.GROUPING, _("Settings"), False),
	# Advanced Audio Properties
	# Translators: the check box that shows volumes in percent in Advanced Audio Properties
	(".widget.usePercent", None, _("Show volume in percent"), True),
	# Tools, Output Timer
	# Translators: Output Timer field
	(".streamingTimerHours", None, _("Stop streaming after, hours"), False),
	# Translators: Output Timer field
	(".streamingTimerMinutes", None, _("Stop streaming after, minutes"), False),
	# Translators: Output Timer field
	(".streamingTimerSeconds", None, _("Stop streaming after, seconds"), False),
	# Translators: Output Timer field
	(".recordingTimerHours", None, _("Stop recording after, hours"), False),
	# Translators: Output Timer field
	(".recordingTimerMinutes", None, _("Stop recording after, minutes"), False),
	# Translators: Output Timer field
	(".recordingTimerSeconds", None, _("Stop recording after, seconds"), False),
	# YouTube broadcast dialog
	# Translators: name of the scrolling area that lists existing broadcasts
	(".ytEventList.scrollArea", R.GROUPING, _("Existing broadcasts, NVDA+Control+Shift+N or B to choose one"), False),
	# Translators: name of the scrolling area that holds the new broadcast's fields
	(".ytEventCreate.scrollArea_2", R.GROUPING, _("New broadcast details"), False),
	# Translators: name of the button that picks the broadcast's thumbnail image
	(".selectFileButton", R.BUTTON, _("Thumbnail: Select file..."), True),
	# Settings, Audio page: this section comes after the OK, Cancel and Apply buttons in OBS's Tab order
	# Translators: name of the push-to-mute and push-to-talk section at the end of the Settings Audio page
	(".audioHotkeysGroupBox", R.GROUPING, _("Audio page hotkeys"), True),
	# Translators: name of the group inside the Audio page hotkeys section
	(".audioHotkeysGroupBox.QWidget", R.GROUPING, _("Push-to-mute and push-to-talk for each audio source"), True),
	# Tools, WebSocket Server Settings
	# Translators: WebSocket Server Settings field
	(".serverPortSpinBox", None, _("Server Port"), True),
	# Translators: WebSocket Server Settings field
	(".serverPasswordLineEdit", None, _("Server Password"), True),
)

# Roles that should always have a name; for these the label just before them is used when OBS gives none.
LABELLED_ROLES = {
	R.EDITABLETEXT, R.COMBOBOX, R.SPINBUTTON, R.SLIDER, R.LIST, R.CHECKBOX, R.BUTTON, R.TREEVIEW, R.TABLE,
}

# The four buttons after each hotkey box on the Hotkeys page, in order.
HOTKEY_BUTTONS = (
	# Translators: hotkey row button that undoes changes; {action} is the hotkey's action
	_("{action}: Revert"),
	# Translators: hotkey row button that clears the key; {action} is the hotkey's action
	_("{action}: Clear"),
	# Translators: hotkey row button that adds another key; {action} is the hotkey's action
	_("{action}: Add another hotkey"),
	# Translators: hotkey row button that removes this key; {action} is the hotkey's action
	_("{action}: Remove this hotkey"),
)

UIA_TextControlTypeId = 50020
UIA_SpinnerControlTypeId = 50016
UIA_SliderControlTypeId = 50015

category = "OBS Access Plus"


def automationId(obj):
	try:
		return obj.UIAAutomationId or ""
	except Exception:
		return ""


def isEditable(obj):
	return obj.role in (controlTypes.Role.EDITABLETEXT, controlTypes.Role.DOCUMENT) or controlTypes.State.EDITABLE in obj.states


def say(text):
	speech.cancelSpeech()
	ui.message(text)


def cleanTimecode(timecode):
	# "01:02:03.456" -> "01:02:03"
	return (timecode or "00:00:00").split(".")[0]


def leftClick(obj):
	location = obj.location
	if not location:
		return False
	x = location.left + location.width // 2
	y = location.top + location.height // 2
	winUser.setCursorPos(x, y)
	winUser.mouse_event(winUser.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
	winUser.mouse_event(winUser.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
	return True


# The parts of a date and time box, by the letter of its Windows format code.
SECTION_NAMES = {
	# Translators: part of a date and time box
	"d": _("day"),
	# Translators: part of a date and time box
	"ddd": _("weekday"),
	# Translators: part of a date and time box
	"M": _("month"),
	# Translators: part of a date and time box
	"y": _("year"),
	# Translators: part of a date and time box
	"h": _("hour"),
	# Translators: part of a date and time box
	"m": _("minute"),
	# Translators: part of a date and time box
	"s": _("second"),
	# Translators: part of a date and time box
	"t": _("AM or PM"),
}


def localeFormat(lcType):
	buf = ctypes.create_unicode_buffer(100)
	if ctypes.windll.kernel32.GetLocaleInfoEx(None, lcType, buf, 100):
		return buf.value
	return ""


def dateTimeSectionNames():
	"""Names of the parts of Qt's short date and time, in order (Qt uses the Windows short formats)."""
	fmt = localeFormat(0x1F) + " " + localeFormat(0x79)  # LOCALE_SSHORTDATE, LOCALE_SSHORTTIME
	fmt = re.sub(r"'[^']*'", " ", fmt)
	names = []
	for match in re.finditer(r"([dMyhHmst])\1*", fmt):
		code = match.group(0)
		key = "ddd" if code.startswith("ddd") else code[0].replace("H", "h")
		names.append(SECTION_NAMES[key])
	return names


class ScheduledTime(UIA):
	"""The date and time box of the YouTube broadcast dialog.
	Qt moves between its parts with Tab, Shift+Tab, Left and Right, and changes the current part with Up and Down,
	but only the whole value is reported. This names the box and reports the part and its value instead."""

	_lastSection = None

	def _get_name(self):
		# Translators: name of the scheduled date and time box in the YouTube broadcast dialog
		return _("Scheduled date and time")

	def _get_description(self):
		# Translators: help for the scheduled date and time box
		return _("Tab or Left and Right arrows move between parts, Up and Down arrows change the value")

	def _currentSection(self):
		"""Returns (part name, part value), from the caret position Qt gives through UIA."""
		pattern = self.UIATextPattern
		document = pattern.DocumentRange
		text = document.GetText(-1)
		selection = pattern.GetSelection().GetElement(0)
		before = document.Clone()
		before.MoveEndpointByRange(1, selection, 0)  # its end moves to the selection's start
		caret = len(before.GetText(-1))
		parts = list(re.finditer(r"\d+|[^\W\d_]+", text))
		if not parts:
			return None, text
		index = next((i for i, part in enumerate(parts) if part.start() <= caret <= part.end()), None)
		if index is None:
			index = next((i for i, part in enumerate(parts) if part.start() > caret), len(parts) - 1)
		names = dateTimeSectionNames()
		name = names[index] if len(names) == len(parts) else None
		return name, parts[index].group(0)

	def reportSection(self, valueChanged=False):
		try:
			if not self.UIAElement.CurrentHasKeyboardFocus:
				return
			name, value = self._currentSection()
		except Exception:
			log.debugWarning("OBS Access Plus: could not read the date and time box", exc_info=True)
			say(self.value or "")
			return
		if valueChanged and name == self._lastSection:
			say(value)
		else:
			say("{}, {}".format(name, value) if name else value)
		self._lastSection = name

	@script(gestures=["kb:leftArrow", "kb:rightArrow", "kb:home", "kb:end", "kb:tab", "kb:shift+tab"])
	def script_moveSection(self, gesture):
		gesture.send()
		core.callLater(100, self.reportSection)

	@script(gestures=["kb:upArrow", "kb:downArrow", "kb:pageUp", "kb:pageDown"])
	def script_changeSection(self, gesture):
		gesture.send()
		core.callLater(100, self.reportSection, True)

	def event_gainFocus(self):
		super().event_gainFocus()
		try:
			name, value = self._currentSection()
			self._lastSection = name
			if name:
				ui.message("{}, {}".format(name, value))
		except Exception:
			pass

	def event_valueChange(self):
		# Reported by the scripts above; NVDA would only say the whole date again.
		pass

	def event_caret(self):
		pass


class VolumeSlider(UIA):
	"""A volume slider in the Audio Mixer.
	OBS ignores Up and Down here, its arrow and page steps are a few hundredths of a dB, and it reports
	no change to screen readers. With the WebSocket server on, the add-on sets the volume itself in
	whole dB steps; either way it says the new value."""

	# key: change in dB
	STEPS = {"upArrow": 1, "rightArrow": 1, "downArrow": -1, "leftArrow": -1, "pageUp": 5, "pageDown": -5}

	def _liveValue(self):
		try:
			return self.UIAElement.GetCurrentPropertyValue(UIA_ValueValuePropertyId) or ""
		except Exception:
			return ""

	def _sourceName(self):
		# ...vVolumeWidgets.<source>.volMeterFrame.VolumeSlider (hVolumeWidgets in the horizontal layout)
		aid = automationId(self)
		if "VolumeWidgets." not in aid:
			return None
		return aid.split("VolumeWidgets.", 1)[1].rsplit(".volMeterFrame", 1)[0]

	@script(gestures=["kb:upArrow", "kb:downArrow", "kb:leftArrow", "kb:rightArrow", "kb:pageUp", "kb:pageDown", "kb:home", "kb:end"])
	def script_changeVolume(self, gesture):
		step = self.STEPS.get(gesture.mainKeyName)
		name = self._sourceName()
		if step and name and self.appModule.wsConnected and self._stepVolume(name, step):
			return
		before = self._liveValue()
		gesture.send()
		core.callLater(40, self._reportVolume, before, 0)

	def _stepVolume(self, name, step):
		volume = self.appModule.wsRequest("GetInputVolume", {"inputName": name})
		if volume is None:
			return False
		current = volume.get("inputVolumeDb")
		if current is None or current < -96:
			current = -61.0  # from silence, the first step up gives -60 dB
		top = max(0.0, current)  # the slider ends at 0 dB; Advanced Audio Properties can go higher
		new = min(top, float(round(current) + step))
		if new < -60:
			new = -100.0  # silence
		if self.appModule.wsRequest("SetInputVolume", {"inputName": name, "inputVolumeDb": new}) is None:
			return False
		say("-inf dB" if new <= -96 else f"{new:.1f} dB")
		return True

	def _reportVolume(self, before, attempt):
		value = self._liveValue()
		if value == before and attempt < 4:
			# Not changed yet, or at the top or bottom; wait a little more before saying it.
			core.callLater(40, self._reportVolume, before, attempt + 1)
			return
		if value:
			say(value)

	def event_valueChange(self):
		# Reported by the script above.
		pass


class PropertySlider(UIA):
	"""A slider in source or filter properties. Its own value is an internal step number (Gain at 0 dB says 300);
	the real value, with its unit, is in the number box after it. Report that one instead."""

	def _spinElement(self):
		try:
			walker = UIAHandler.handler.clientObject.ControlViewWalker
			sibling = walker.GetNextSiblingElement(self.UIAElement)
			if sibling and sibling.CurrentControlType == UIA_SpinnerControlTypeId:
				return sibling
		except Exception:
			pass
		return None

	def _realValue(self):
		spin = self._spinElement()
		if spin is None:
			return None
		try:
			return spin.GetCurrentPropertyValue(UIA_ValueValuePropertyId) or None
		except Exception:
			return None

	def _get_value(self):
		return self._realValue() or super().value

	@script(gestures=["kb:upArrow", "kb:downArrow", "kb:leftArrow", "kb:rightArrow", "kb:pageUp", "kb:pageDown", "kb:home", "kb:end"])
	def script_changeValue(self, gesture):
		before = self._realValue()
		gesture.send()
		core.callLater(40, self._report, before, 0)

	def _report(self, before, attempt):
		value = self._realValue()
		if value == before and attempt < 3:
			core.callLater(40, self._report, before, attempt + 1)
			return
		say(value or super().value or "")

	def event_valueChange(self):
		# Reported by the script above, with the real value.
		pass


class MainWindowControl(UIA):
	"""Any control of the main window. Qt sends a focus event from the main window when a menu closes,
	even if that menu opened a dialog in front. Drop such events, so NVDA doesn't leave the dialog."""

	def _get_shouldAllowUIAFocusEvent(self):
		try:
			user32 = ctypes.windll.user32
			root = user32.GetAncestor(self.windowHandle, 2)  # GA_ROOT
			foreground = user32.GetForegroundWindow()
			# Drop it only when the window in front is a dialog that this window owns.
			# Menu drop-downs are separate windows too, but they don't take the foreground.
			if root and foreground != root and user32.GetWindow(foreground, 4) == root:  # GW_OWNER
				return False
		except Exception:
			pass
		return super().shouldAllowUIAFocusEvent


class ObsButton(UIA):
	"""Any OBS button. Some (Add in the Filters dialog, for example) open a menu with nothing chosen;
	after a press, move into such a menu so NVDA reads its first item."""

	@script(gestures=["kb:space", "kb:enter"])
	def script_press(self, gesture):
		gesture.send()
		core.callLater(200, self.appModule._enterOpenMenu)


class SettingsDialog(UIA):
	"""The Settings window. NVDA reads labels that belong to no control as the dialog's text
	("Snap Sensitivity, Multiview Layout" from the General page) when it opens; that only confuses."""

	def _get_description(self):
		return ""


class AppModule(appModuleHandler.AppModule):

	category = category

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self._startupFocusDone = False
		self._broadcastIndex = -1
		self._chosenBroadcast = ""
		self._pendingBroadcast = None
		self._pendingSince = 0.0
		self._menuTitle = None
		self._quietFocus = None
		# (source name, time) of a source just added, so the focus can follow it back in the Sources list.
		self._newSource = None
		self._webSocketOffered = False
		self._enabledThisSession = False
		try:
			self.ws = Connection(self._onObsEvent)
		except Exception:
			log.error("OBS Access Plus: could not start the WebSocket connection", exc_info=True)
			self.ws = None

	def terminate(self):
		if self.ws:
			self.ws.stop()
		super().terminate()

	# ---------- helpers ----------

	@property
	def wsConnected(self):
		return bool(self.ws and self.ws.connected)

	def wsRequest(self, requestType, data=None):
		"""Returns responseData, or None when OBS can't be reached through the WebSocket."""
		if not self.wsConnected:
			return None
		try:
			return self.ws.request(requestType, data)
		except obsws.OBSWSError as e:
			log.debugWarning(f"OBS Access Plus: {requestType} failed: {e}")
			return None

	def asUIA(self, obj):
		"""Returns obj as a UIA object, building one from its window if NVDA chose another API for it."""
		if obj is None or isinstance(obj, UIA):
			return obj
		try:
			handler = UIAHandler.handler
			element = handler.clientObject.ElementFromHandleBuildCache(obj.windowHandle, handler.baseCacheRequest)
			return UIA(UIAElement=element) if element else None
		except Exception:
			return None

	def realForegroundWindow(self):
		"""The window Windows reports as foreground, as a UIA object."""
		try:
			handler = UIAHandler.handler
			element = handler.clientObject.ElementFromHandleBuildCache(winUser.getForegroundWindow(), handler.baseCacheRequest)
			return UIA(UIAElement=element) if element else None
		except Exception:
			return None

	def foregroundWithId(self, aid):
		"""Returns the OBS window (main window or dialog) with this AutomationId if it has the focus.

		NVDA's own foreground object can stay on the main window while a Qt dialog is open,
		so this checks the focus and the real foreground window instead.
		"""
		focusId = automationId(api.getFocusObject())
		if focusId != aid and not focusId.startswith(aid + "."):
			return None
		window = self.realForegroundWindow()
		if window and automationId(window) == aid:
			return window
		# Fall back to walking up from the focus.
		obj = api.getFocusObject()
		for _step in range(40):
			if obj is None:
				break
			if automationId(obj) == aid:
				return self.asUIA(obj)
			obj = obj.parent
		return None

	def mainWindow(self):
		return self.foregroundWithId(MAIN)

	def find(self, root, aid=None, className=None, findAll=False):
		"""Finds descendants of root by AutomationId and/or class name, wherever they are in the tree."""
		if not root or not isinstance(root, UIA):
			return [] if findAll else None
		handler = UIAHandler.handler
		client = handler.clientObject
		conditions = []
		if aid:
			conditions.append(client.CreatePropertyCondition(UIA_AutomationIdPropertyId, aid))
		if className:
			conditions.append(client.CreatePropertyCondition(UIA_ClassNamePropertyId, className))
		condition = conditions[0] if len(conditions) == 1 else client.CreateAndCondition(conditions[0], conditions[1])
		try:
			if findAll:
				array = root.UIAElement.FindAllBuildCache(TreeScope_Descendants, condition, handler.baseCacheRequest)
				if not array:
					return []
				return [UIA(UIAElement=array.GetElement(i)) for i in range(array.Length)]
			element = root.UIAElement.FindFirstBuildCache(TreeScope_Descendants, condition, handler.baseCacheRequest)
			return UIA(UIAElement=element) if element else None
		except Exception:
			log.debugWarning("OBS Access Plus: UIA search failed", exc_info=True)
			return [] if findAll else None

	def pressButton(self, root, aid):
		button = self.find(root, aid)
		if not button:
			return None
		button.doAction()
		return button

	def mixerSources(self, root):
		"""Returns [(name, volumeControlObject)] in the order shown in the audio mixer."""
		dock = self.find(root, MIXER_DOCK)
		result = []
		seen = set()
		for control in self.find(dock, className="VolumeControl", findAll=True):
			aid = automationId(control)
			nameButton = self.find(control, aid + ".VolumeName")
			name = nameButton.name if nameButton and nameButton.name else aid.rpartition("VolumeWidgets.")[2]
			if name and name not in seen:
				seen.add(name)
				result.append((name, control))
		return result

	def mainWindowGuard(self, gesture):
		"""Returns the main window when the focus is in it; otherwise says where the command works."""
		main = self.mainWindow()
		if not main:
			# Translators: said when a main-window command is pressed in another OBS window
			say(_("This command works in the OBS main window."))
		return main

	# ---------- NVDA events ----------

	def chooseNVDAObjectOverlayClasses(self, obj, clsList):
		if isinstance(obj, UIA) and automationId(obj).endswith(".scheduledTime"):
			clsList.insert(0, ScheduledTime)
		elif isinstance(obj, UIA) and automationId(obj) in (SETTINGS, FILTERS, "OBSApp.OBSBasicProperties", COLOR_DIALOG, "OBSApp.OBSAdvAudio"):
			clsList.insert(0, SettingsDialog)
		elif isinstance(obj, UIA) and obj.role == R.SLIDER and self._className(obj) == "VolumeSlider":
			clsList.insert(0, VolumeSlider)
		elif isinstance(obj, UIA) and obj.role == R.SLIDER and self._className(obj) in ("DoubleSlider", "SliderIgnoreScroll"):
			clsList.insert(0, PropertySlider)
		elif isinstance(obj, UIA) and obj.role == R.BUTTON:
			clsList.insert(0, ObsButton)
		if isinstance(obj, UIA) and automationId(obj).startswith(MAIN + "."):
			clsList.insert(0, MainWindowControl)

	@staticmethod
	def _className(obj):
		try:
			return obj.UIAElement.cachedClassName or ""
		except Exception:
			return ""

	def event_NVDAObject_init(self, obj):
		if obj.role == R.WINDOW and obj.name == "obs64":
			# The window around a context menu: without this NVDA says "obs64 window" before the first item.
			obj.presentationType = obj.presType_layout
			return
		if not isinstance(obj, UIA):
			return
		aid = automationId(obj)
		if not aid:
			return
		try:
			newName = self._fixedName(obj, aid)
		except Exception:
			log.debugWarning("OBS Access Plus: naming a control failed", exc_info=True)
			return
		if newName:
			obj.name = newName
		try:
			help = self._helpFor(obj, aid)
			if help:
				obj.description = help
		except Exception:
			log.debugWarning("OBS Access Plus: describing a control failed", exc_info=True)
		if aid == SOURCES_LIST and obj.role == R.LIST:
			try:
				if not UIAHandler.handler.clientObject.ControlViewWalker.GetFirstChildElement(obj.UIAElement):
					# Translators: said on the Sources list when the scene has no sources
					obj.description = _("Empty. Press the Applications key, then choose Add Source.")
			except Exception:
				pass
		if obj.role in (R.BUTTON, R.COMBOBOX):
			# Qt reports the key that works the control ("Enter", "Down") as its shortcut on every button
			# and combo box. It is noise, not a shortcut; keep real ones such as Alt+S.
			try:
				if obj.keyboardShortcut in ("Enter", "Return", "Space", "Down", "Up"):
					obj.keyboardShortcut = ""
			except Exception:
				pass

	# Roles that are never given help: labels repeat the names of the fields they belong to.
	_NO_HELP_ROLES = {R.STATICTEXT, R.LABEL, R.LISTITEM, R.TREEVIEWITEM, R.MENUITEM, R.WINDOW, R.DIALOG, R.PANE}

	def _helpFor(self, obj, aid):
		"""Plain-language help for a control, read by NVDA after its name; None when there is none."""
		if not config.conf["obsAccessPlus"]["describeControls"]:
			return None
		if obj.role in self._NO_HELP_ROLES:
			return None
		if aid.startswith(SETTINGS + "."):
			# A group's title repeats the label of the check box or field inside it.
			return None if obj.role == R.GROUPING else descriptions.forSettings(obj.name)
		if aid.startswith((MAIN + ".", COLOR_DIALOG + ".", SOURCE_SELECT + ".")):
			return descriptions.forId(aid)
		return None

	def _audioHotkeySource(self, element):
		"""Settings, Audio page: the audio source label that comes before a push-to-mute or push-to-talk control."""
		try:
			walker = UIAHandler.handler.clientObject.ControlViewWalker
			sibling = walker.GetPreviousSiblingElement(element)
			while sibling:
				if sibling.CurrentClassName == "OBSSourceLabel":
					return sibling.CurrentName
				sibling = walker.GetPreviousSiblingElement(sibling)
		except Exception:
			log.debugWarning("OBS Access Plus: audio hotkey source", exc_info=True)
		return None

	def _selectedSettingsPage(self, element):
		"""The name of the page chosen in the Settings pages list, found from any element of the Settings window."""
		try:
			client = UIAHandler.handler.clientObject
			walker = client.ControlViewWalker
			window = element
			while window and window.CurrentAutomationId != SETTINGS:
				window = walker.GetParentElement(window)
			if not window:
				return None
			pages = window.FindFirst(TreeScope_Descendants, client.CreatePropertyCondition(UIA_AutomationIdPropertyId, SETTINGS + ".listWidget"))
			if not pages:
				return None
			selected = pages.FindFirst(TreeScope_Descendants, client.CreatePropertyCondition(UIA_SelectionItemIsSelectedPropertyId, True))
			return selected.CurrentName if selected else None
		except Exception:
			log.debugWarning("OBS Access Plus: Settings page name", exc_info=True)
			return None

	def _fixedName(self, obj, aid):
		"""Returns a better name for obj, or None to keep the one OBS gives."""
		name = obj.name
		role = obj.role
		if role == R.LISTITEM and name and aid in (SOURCES_LIST, SCENES_LIST):
			return self._listItemState(aid, name)
		if aid.startswith(STUDIO_MIDDLE) and not name:
			return self._studioControlName(obj, aid)
		if aid == SOURCES_LIST + ".qt_scrollarea_viewport.SourceTreeItem" and not name:
			# After renaming with F2, OBS leaves the focus on the row's own widget, which has no name.
			text = self._childText(obj.UIAElement) or self._selectedSourceName()
			if text:
				obj.role = R.LISTITEM
				return self._listItemState(SOURCES_LIST, text) or text
		found, fixed = self._tableName(aid, role, name)
		if found:
			return fixed
		# Advanced Audio Properties: "Track 1" to "Track 6" are repeated for every source; say which.
		if name and name.startswith("Track ") and aid.startswith("OBSApp.OBSAdvAudio."):
			source = self._trackSource(obj)
			if source:
				# Translators: an audio track check box in Advanced Audio Properties; {track} e.g. "Track 1", {source} the source
				return _("{track} for {source}").format(track=name, source=source)
			return None
		# Settings, Audio page: the push-to-mute and push-to-talk controls repeat for every audio source; say which.
		if name and ".audioHotkeysGroupBox.QWidget." in aid and role in (R.CHECKBOX, R.SPINBUTTON):
			source = self._audioHotkeySource(obj.UIAElement)
			# Translators: a push-to-mute or push-to-talk control on the Settings Audio page; {source} is the audio source
			return _("{source}: {control}").format(source=source, control=name) if source else None
		# Filters dialog: both lists have Add, Remove, Move Up and Move Down buttons; say which list they belong to.
		if name and role == R.BUTTON and (aid.startswith(FILTERS + ".asyncWidget.") or aid.startswith(FILTERS + ".effectWidget.")):
			walker = UIAHandler.handler.clientObject.ControlViewWalker
			row = walker.GetParentElement(obj.UIAElement)
			listArea = walker.GetParentElement(row) if row else None
			label = self._childText(listArea) if listArea else None
			# Translators: a button of one of the Filters dialog's lists; {list} e.g. Effect Filters, {button} e.g. Add
			return _("{list}: {button}").format(list=label, button=name) if label else None
		# Source and filter properties: a color or font is shown as a label, its value, then a "Select color"
		# or "Select font" button that says neither. Name the button after both.
		if name and role == R.BUTTON and ".PropertiesContainer." in aid:
			walker = UIAHandler.handler.clientObject.ControlViewWalker
			value = walker.GetPreviousSiblingElement(obj.UIAElement)
			label = walker.GetPreviousSiblingElement(value) if value else None
			if value and label and value.CurrentControlType == UIA_TextControlTypeId and label.CurrentControlType == UIA_TextControlTypeId:
				# Translators: a color or font button in properties; {label} e.g. Color Add, {button} Select color, {value} e.g. #000000
				return _("{label}: {button}, {value}").format(
					label=label.CurrentName.strip().rstrip(":"), button=name, value=" ".join((value.CurrentName or "").split()),
				)
			return None
		if name:
			return None
		# The unlabeled toggle beside each mixer mute button turns audio monitoring on and off.
		if "VolumeWidgets." in aid and aid.endswith(".QPushButton") and role == R.CHECKBOX:
			source = aid.rsplit(".QPushButton", 1)[0].split("VolumeWidgets.", 1)[-1]
			# Translators: name given to the unlabeled monitoring button of a mixer source; {source} is its name
			return _("Audio monitoring for {source}").format(source=source)
		# Settings: each page sits in a scroll area without a name, the first Tab stop after the pages list.
		if role == R.GROUPING and aid.startswith(SETTINGS + ".settingsPages.") and aid.count(".") == 4:
			page = self._selectedSettingsPage(obj.UIAElement)
			# Translators: name of the area that holds a Settings page; {page} is its name, such as General
			return _("{page} page").format(page=page) if page else None
		# Filters dialog: the filters in the lists have no name; their names are in separate widgets.
		if role == R.LISTITEM and (aid.endswith(".asyncFilters") or aid.endswith(".effectFilters")):
			return self._filterItemName(obj)
		if role not in LABELLED_ROLES:
			return None
		element = obj.UIAElement
		walker = UIAHandler.handler.clientObject.ControlViewWalker
		parent = walker.GetParentElement(element)
		# Filters dialog: the check box before each filter's name turns that filter on and off.
		if role == R.CHECKBOX and parent and parent.CurrentClassName == "VisibilityItemWidget":
			label = self._childText(parent)
			# Translators: the check box that turns a filter on or off; {filter} is the filter's name
			return _("{filter} enabled").format(filter=label) if label else None
		# Hotkeys page: each row is a group named after its action, holding a key box and four buttons per key.
		if parent and parent.CurrentClassName == "OBSHotkeyWidget":
			action = parent.CurrentName
			if element.CurrentClassName == "OBSHotkeyEdit" or aid.endswith(".OBSHotkeyEdit"):
				# Translators: name of a hotkey box on the Hotkeys page; {action} is what the hotkey does
				return _("{action} hotkey").format(action=action)
			if role == R.BUTTON:
				position = 0
				sibling = walker.GetPreviousSiblingElement(element)
				while sibling and not sibling.CurrentAutomationId.endswith(".OBSHotkeyEdit"):
					position += 1
					sibling = walker.GetPreviousSiblingElement(sibling)
				if 0 <= position < len(HOTKEY_BUTTONS):
					return HOTKEY_BUTTONS[position].format(action=action)
			return None
		# The text box inside a spin box: use the spin box's name (after this add-on's own fixes).
		if parent and role == R.EDITABLETEXT and parent.CurrentControlType == UIA_SpinnerControlTypeId:
			parentName = parent.CurrentName
			found, fixed = self._tableName(parent.CurrentAutomationId, R.SPINBUTTON, parentName)
			return (fixed if found and fixed else parentName) or self._labelBefore(parent)
		# Anything else unlabeled: use the text label just before it, as in source Properties dialogs.
		return self._labelBefore(element)

	@staticmethod
	def _labelBefore(element):
		"""The text label just before element. A number box that follows a slider (in source and filter properties)
		shares the slider's label."""
		walker = UIAHandler.handler.clientObject.ControlViewWalker
		sibling = walker.GetPreviousSiblingElement(element)
		if sibling and sibling.CurrentControlType == UIA_SliderControlTypeId and element.CurrentControlType == UIA_SpinnerControlTypeId:
			sibling = walker.GetPreviousSiblingElement(sibling)
		if sibling and sibling.CurrentControlType == UIA_TextControlTypeId and sibling.CurrentName:
			return sibling.CurrentName.strip().rstrip(":")
		return None

	def _studioControlName(self, obj, aid):
		"""Studio Mode: the unnamed controls between the preview and the program view."""
		if obj.role == R.SLIDER:
			# Translators: the slider in Studio Mode that does a transition by hand
			return _("T-Bar")
		if obj.role != R.BUTTON:
			return None
		walker = UIAHandler.handler.clientObject.ControlViewWalker
		before = walker.GetPreviousSiblingElement(obj.UIAElement)
		if before and before.CurrentName == "Transition":
			# Translators: Studio Mode, the gear button next to Transition (Duplicate Scene, Swap Preview/Program...)
			return _("Transition options")
		if before and before.CurrentControlType == UIA_TextControlTypeId:
			# Translators: Studio Mode, the + button after "Quick Transitions"
			return _("Add quick transition")
		return None

	def _selectedSourceName(self):
		window = self.realForegroundWindow()
		for item in self.find(window, SOURCES_LIST, findAll=True):
			try:
				if item.UIAElement.CachedControlType == 50007 and item.UIAElement.GetCurrentPropertyValue(UIA_SelectionItemIsSelectedPropertyId):
					return item.UIAElement.CurrentName
			except Exception:
				continue
		return None

	@staticmethod
	def _childText(element):
		"""The name of the first text label inside element."""
		walker = UIAHandler.handler.clientObject.ControlViewWalker
		child = walker.GetFirstChildElement(element)
		while child:
			if child.CurrentControlType == UIA_TextControlTypeId and child.CurrentName:
				return child.CurrentName
			child = walker.GetNextSiblingElement(child)
		return None

	def _filterItemName(self, obj):
		"""Filters dialog: a filter's name. The widgets that show the names can't be reached through
		UI Automation, so the names come from OBS through the WebSocket, in the order the dialog lists them."""
		if not self.wsConnected:
			return None
		try:
			walker = UIAHandler.handler.clientObject.ControlViewWalker
			element = obj.UIAElement
			window = element
			while window and window.CurrentAutomationId != FILTERS:
				window = walker.GetParentElement(window)
			match = re.match(r"^[^']*'(.*)'$", window.CurrentName if window else "")
			if not match:
				return None
			index = 0
			sibling = walker.GetPreviousSiblingElement(element)
			while sibling:
				index += 1
				sibling = walker.GetPreviousSiblingElement(sibling)
			filters = self._sourceFilters(match.group(1))
			isAsync = automationId(obj).endswith(".asyncFilters")
			shown = [f for f in filters if (f.get("filterKind") in ASYNC_FILTER_KINDS) == isAsync]
			if index >= len(shown):
				return None
			name = shown[index].get("filterName")
			if shown[index].get("filterEnabled") is False:
				# Translators: a filter in the Filters dialog that is turned off; {filter} is its name
				return _("{filter}, off").format(filter=name)
			return name
		except Exception:
			log.debugWarning("OBS Access Plus: filter name", exc_info=True)
			return None

	def _sourceFilters(self, source):
		"""The source's filters in order, asked from OBS at most once a second while arrowing through the list."""
		cached = getattr(self, "_filtersCache", None)
		if cached and cached[0] == source and time.monotonic() - cached[1] < 1:
			return cached[2]
		data = self.wsRequest("GetSourceFilterList", {"sourceName": source}) or {}
		filters = sorted(data.get("filters", []), key=lambda f: f.get("filterIndex", 0))
		self._filtersCache = (source, time.monotonic(), filters)
		return filters

	# ---------- Scenes and Sources: state from OBS ----------

	def _cached(self, key, fetch, seconds=1.0):
		"""fetch(), remembered for a moment: naming list items asks for the same thing many times."""
		cache = self.__dict__.setdefault("_stateCache", {})
		hit = cache.get(key)
		if hit and time.monotonic() - hit[0] < seconds:
			return hit[1]
		value = fetch()
		cache[key] = (time.monotonic(), value)
		return value

	def _forgetState(self):
		self.__dict__.get("_stateCache", {}).clear()

	def _studioMode(self):
		return self._cached("studio", lambda: (self.wsRequest("GetStudioModeEnabled") or {}).get("studioModeEnabled", False))

	def _sourcesScene(self):
		"""The scene whose sources the Sources dock shows: the preview scene in Studio Mode, otherwise the live one."""
		def fetch():
			if self._studioMode():
				data = self.wsRequest("GetCurrentPreviewScene") or {}
				return data.get("currentPreviewSceneName") or data.get("sceneName")
			data = self.wsRequest("GetCurrentProgramScene") or {}
			return data.get("currentProgramSceneName") or data.get("sceneName")
		return self._cached("sourcesScene", fetch)

	def _sceneItems(self, scene=None):
		"""The scene's items, top of the Sources list first."""
		scene = scene or self._sourcesScene()
		if not scene:
			return []
		def fetch():
			data = self.wsRequest("GetSceneItemList", {"sceneName": scene}) or {}
			return sorted(data.get("sceneItems", []), key=lambda item: item.get("sceneItemIndex", 0), reverse=True)
		return self._cached(("items", scene), fetch)

	def _sceneItem(self, sourceName):
		return next((item for item in self._sceneItems() if item.get("sourceName") == sourceName), None)

	def _listItemState(self, aid, name):
		"""Sources list: add "hidden" and "locked", which OBS shows only as icons.
		Scenes list in Studio Mode: add "live" and "preview"."""
		if not self.wsConnected:
			return None
		parts = []
		if aid == SOURCES_LIST:
			item = self._sceneItem(name)
			if not item:
				return None
			if item.get("sceneItemEnabled") is False:
				# Translators: added to a source's name in the Sources list when it is hidden
				parts.append(_("hidden"))
			if item.get("sceneItemLocked"):
				# Translators: added to a source's name in the Sources list when it is locked
				parts.append(_("locked"))
		elif self._studioMode():
			program = self._cached("program", lambda: (self.wsRequest("GetCurrentProgramScene") or {}).get("currentProgramSceneName"))
			if name == program:
				# Translators: added to a scene's name in Studio Mode when it is the one on the stream
				parts.append(_("live"))
			if name == self._sourcesScene():
				# Translators: added to a scene's name in Studio Mode when it is in the preview
				parts.append(_("preview"))
		return ", ".join([name] + parts) if parts else None

	def _tableName(self, aid, role, name):
		"""Looks aid up in NAME_FIXES. Returns (matched, newName or None to keep the current name)."""
		for suffix, wantedRole, fixed, replace in NAME_FIXES:
			if aid.endswith(suffix) and (wantedRole is None or role == wantedRole):
				return True, (fixed if (replace or not name) else None)
		return False, None

	def _trackSource(self, obj):
		"""In Advanced Audio Properties, finds the source a track check box belongs to."""
		walker = UIAHandler.handler.clientObject.ControlViewWalker
		group = walker.GetParentElement(obj.UIAElement)
		sibling = walker.GetPreviousSiblingElement(group) if group else None
		for _step in range(3):
			if not sibling:
				break
			# e.g. "Audio Monitoring for 'Desktop Audio'"
			text = sibling.CurrentName or ""
			if " for '" in text and text.endswith("'"):
				return text.split(" for '", 1)[1][:-1]
			sibling = walker.GetPreviousSiblingElement(sibling)
		return None

	def _announceMenuTitle(self, obj):
		"""When a menu of the menu bar opens, Qt moves the focus to its first item about 50 ms after the title,
		and NVDA cuts off the title ("File", "Edit"...). Say the title again before the first item."""
		try:
			if obj.role != R.MENUITEM:
				return
			parent = obj.parent
			if parent and parent.role == R.MENUBAR:
				self._menuTitle = (obj.name, time.time())
				return
			if self._menuTitle and time.time() - self._menuTitle[1] < 1.5:
				# Translators: said when a menu of the menu bar opens; {name} is the menu, such as File
				ui.message(_("{name} menu").format(name=self._menuTitle[0].replace("&", "")))
			self._menuTitle = None
		except Exception:
			log.debugWarning("OBS Access Plus: menu title", exc_info=True)

	def event_gainFocus(self, obj, nextHandler):
		self._announceMenuTitle(obj)
		focusId = automationId(obj)
		if self._quietFocus:
			quietId, since = self._quietFocus
			if focusId == quietId and time.monotonic() - since < 1:
				# Only a step on the way to another control (see script_focusDock).
				return
			self._quietFocus = None
		nextHandler()
		if focusId == SOURCES_LIST and obj.role == R.LISTITEM and self._newSource:
			self._followNewSource(obj)
		if focusId.startswith(MAIN + "."):
			# Back in the main window: a new visit to the broadcast dialog starts from the top again.
			self._broadcastIndex = -1
			if self._pendingBroadcast:
				core.callLater(700, self._reportBroadcastResult)
		elif self._pendingBroadcast and not focusId.startswith(YT_DIALOG):
			# Another window took the focus, most likely an OBS error box: don't claim success.
			window = self.realForegroundWindow()
			if window and "error" in (window.name or "").lower():
				self._pendingBroadcast = None

	def _followNewSource(self, obj):
		"""After Add Source, OBS selects the new source at the top of the list but leaves the focus on the old row.
		Move the focus to the new one, as a sighted user sees it selected."""
		name, since = self._newSource
		self._newSource = None
		if time.monotonic() - since > 300 or self._rawName(obj) == name:
			return
		items = self._sceneItems()
		if items and items[0].get("sourceName") == name:
			keyboardHandler.KeyboardInputGesture.fromName("home").send()

	def _reportBroadcastResult(self):
		pending, self._pendingBroadcast = self._pendingBroadcast, None
		if not pending or time.monotonic() - self._pendingSince > 120:
			return
		kind, name = pending
		if kind == "select":
			# Translators: said after a YouTube broadcast was selected; {name} is its title
			text = _("Broadcast selected: {name}.").format(name=name) if name else _("Broadcast selected.")
		else:
			# Translators: said after a YouTube broadcast was created or scheduled; {name} is its title
			text = _("Broadcast created: {name}.").format(name=name) if name else _("Broadcast created.")
		# Translators: hint after a broadcast is ready
		ui.message(text + " " + _("Press NVDA+Control+Shift+L when you want to start streaming."))

	def event_foreground(self, obj, nextHandler):
		previous = automationId(api.getForegroundObject())
		nextHandler()
		fromDialog = previous.startswith("OBSApp.") and previous not in (MAIN, "OBSApp.QMenu")
		if automationId(obj) == MAIN and self._startupFocusDone and fromDialog:
			# Back from an OBS dialog: Qt often sends no focus event, so NVDA would stay silent.
			core.callLater(150, self._announceRealFocus)
		if not self._startupFocusDone and automationId(obj) == MAIN:
			self._startupFocusDone = True
			core.callLater(600, self._focusScenesOnStartup)
			core.callLater(3000, self._offerWebSocketOnStartup)

	def _mainWindowFree(self):
		"""The main window, when it is in front and no OBS dialog (update, error, Settings...) is open over it;
		otherwise None. While a dialog is open, OBS disables the main window."""
		main = self.realForegroundWindow()
		if not main or automationId(main) != MAIN:
			return None
		try:
			if not main.UIAElement.CurrentIsEnabled:
				return None
		except Exception:
			return None
		focusId = automationId(api.getFocusObject())
		if focusId.startswith("OBSApp.") and not focusId.startswith(MAIN):
			return None
		return main

	def _focusScenesOnStartup(self):
		# Not mainWindow(): that needs the focus to be inside the main window already.
		# Never pull the focus away from a dialog OBS shows at startup, such as the update offer.
		main = self._mainWindowFree()
		if not main:
			return
		focusId = automationId(api.getFocusObject())
		# Leave the focus alone if it already landed on a real control in the main window.
		if focusId.startswith(MAIN + ".") and not focusId.endswith(".preview"):
			return
		scenes = self.find(main, SCENES_LIST)
		if scenes:
			scenes.setFocus()

	# ---------- offer to turn on the WebSocket server ----------

	def _offerWebSocketOnStartup(self, attempt=0):
		if self._webSocketOffered or not self.ws or self.ws.enabledInObs:
			return
		if not self._mainWindowFree():
			# A dialog (the update offer, for example) or another program is in front: don't cover it; ask later.
			if attempt < 60:
				core.callLater(5000, self._offerWebSocketOnStartup, attempt + 1)
			return
		try:
			ask = config.conf["obsAccessPlus"]["askToEnableWebSocket"]
		except Exception:
			ask = True
		if ask:
			self.offerWebSocket()

	def offerWebSocket(self):
		"""Asks whether to turn on OBS's WebSocket server. Nothing changes unless the user says yes."""
		self._webSocketOffered = True

		def show():
			dialog = wx.MessageDialog(
				gui.mainFrame,
				# Translators: question asked in OBS when its WebSocket server is off
				_("The OBS WebSocket server is off. With it on, this add-on announces stream, recording, scene and mute "
					"changes by itself, even when OBS is in the background, and switches scenes and mutes sources directly.\n\n"
					"Turn it on? The add-on changes only that setting, in OBS's own WebSocket settings file; the server stays "
					"protected by a password. OBS reads the file when it starts, so close OBS and open it again afterwards."),
				# Translators: title of the WebSocket question
				_("OBS Access Plus"),
				wx.YES_NO | wx.CANCEL | wx.ICON_QUESTION,
			)
			# Translators: buttons of the WebSocket question
			dialog.SetYesNoCancelLabels(_("&Turn on"), _("&Not now"), _("&Don't ask again"))
			gui.mainFrame.prePopup()
			try:
				result = dialog.ShowModal()
			finally:
				dialog.Destroy()
				gui.mainFrame.postPopup()
			self._onWebSocketAnswer(result)

		wx.CallAfter(show)

	def _onWebSocketAnswer(self, result):
		if result == wx.ID_YES:
			try:
				wsConfig.enable()
			except OSError:
				log.error("OBS Access Plus: could not write the WebSocket settings", exc_info=True)
				# Translators: said when the WebSocket settings file could not be written
				ui.message(_("Could not change the setting. Turn it on in OBS: Tools menu, WebSocket Server Settings."))
				return
			self._enabledThisSession = True
			# Translators: said after turning the WebSocket server on from OBS
			ui.message(_("WebSocket server turned on. Close OBS and open it again to start it."))
		elif result == wx.ID_CANCEL:
			config.conf["obsAccessPlus"]["askToEnableWebSocket"] = False
			# Translators: said after "Don't ask again"
			ui.message(_("OK. To turn it on later, press NVDA+Control+W in OBS."))

	# ---------- WebSocket events (arrive on a background thread) ----------

	def _onObsEvent(self, eventType, data):
		queueHandler.queueFunction(queueHandler.eventQueue, self._handleObsEvent, eventType, data)

	def _handleObsEvent(self, eventType, data):
		state = data.get("outputState", "")
		if eventType == "StreamStateChanged":
			messages = {
				# Translators: announced when the stream has started
				"OBS_WEBSOCKET_OUTPUT_STARTED": _("Streaming started"),
				# Translators: announced when the stream has stopped
				"OBS_WEBSOCKET_OUTPUT_STOPPED": _("Streaming stopped"),
				# Translators: announced when the stream lost its connection and OBS is retrying
				"OBS_WEBSOCKET_OUTPUT_RECONNECTING": _("Stream disconnected, reconnecting"),
				# Translators: announced when the stream connection came back
				"OBS_WEBSOCKET_OUTPUT_RECONNECTED": _("Stream reconnected"),
			}
		elif eventType == "RecordStateChanged":
			messages = {
				# Translators: announced when recording has started
				"OBS_WEBSOCKET_OUTPUT_STARTED": _("Recording started"),
				# Translators: announced when recording has stopped
				"OBS_WEBSOCKET_OUTPUT_STOPPED": _("Recording stopped"),
				# Translators: announced when recording is paused
				"OBS_WEBSOCKET_OUTPUT_PAUSED": _("Recording paused"),
				# Translators: announced when recording resumes
				"OBS_WEBSOCKET_OUTPUT_RESUMED": _("Recording resumed"),
			}
		elif eventType == "ReplayBufferStateChanged":
			messages = {
				# Translators: announced when the replay buffer starts
				"OBS_WEBSOCKET_OUTPUT_STARTED": _("Replay buffer started"),
				# Translators: announced when the replay buffer stops
				"OBS_WEBSOCKET_OUTPUT_STOPPED": _("Replay buffer stopped"),
			}
		elif eventType == "VirtualcamStateChanged":
			messages = {
				# Translators: announced when the virtual camera starts
				"OBS_WEBSOCKET_OUTPUT_STARTED": _("Virtual camera started"),
				# Translators: announced when the virtual camera stops
				"OBS_WEBSOCKET_OUTPUT_STOPPED": _("Virtual camera stopped"),
			}
		elif eventType == "ReplayBufferSaved":
			# Translators: announced when a replay has been saved
			ui.message(_("Replay saved"))
			return
		elif eventType == "CurrentProgramSceneChanged":
			self._forgetState()
			# Arrowing through the scene list already speaks the scene, except in Studio Mode,
			# where arrowing only changes the preview.
			if self._studioMode() or not automationId(api.getFocusObject()).startswith(SCENES_LIST):
				# Translators: announced when the active scene changes; {scene} is its name
				ui.message(_("Scene: {scene}").format(scene=data.get("sceneName", "")))
			return
		elif eventType in ("SceneItemEnableStateChanged", "SceneItemLockStateChanged", "SceneItemListReindexed",
				"SceneItemCreated", "SceneItemRemoved", "StudioModeStateChanged", "CurrentPreviewSceneChanged"):
			self._forgetState()
			self._sceneItemEvent(eventType, data)
			return
		elif eventType == "InputMuteStateChanged":
			focusId = automationId(api.getFocusObject())
			if focusId.endswith(".QPushButton") and "VolumeWidgets" in focusId:
				return  # NVDA already reports the checkbox change
			name = data.get("inputName", "")
			if data.get("inputMuted"):
				# Translators: announced when an audio source is muted; {source} is its name
				ui.message(_("{source} muted").format(source=name))
			else:
				# Translators: announced when an audio source is unmuted; {source} is its name
				ui.message(_("{source} unmuted").format(source=name))
			return
		else:
			return
		message = messages.get(state)
		if message:
			ui.message(message)

	def _sceneItemEvent(self, eventType, data):
		focus = api.getFocusObject()
		if eventType == "SceneItemEnableStateChanged":
			source = (self.wsRequest("GetSceneItemSource", {"sceneName": data.get("sceneName"), "sceneItemId": data.get("sceneItemId")}) or {}).get("sourceName", "")
			if data.get("sceneItemEnabled"):
				# Translators: announced when a source is shown; {source} is its name
				ui.message(_("{source} shown").format(source=source))
			else:
				# Translators: announced when a source is hidden; {source} is its name
				ui.message(_("{source} hidden").format(source=source))
		elif eventType == "SceneItemLockStateChanged":
			source = (self.wsRequest("GetSceneItemSource", {"sceneName": data.get("sceneName"), "sceneItemId": data.get("sceneItemId")}) or {}).get("sourceName", "")
			# Translators: announced when a source is locked or unlocked; {source} is its name
			ui.message((_("{source} locked") if data.get("sceneItemLocked") else _("{source} unlocked")).format(source=source))
		elif eventType in ("SceneItemCreated", "SceneItemRemoved") and data.get("sceneName") != self._sourcesScene():
			return  # for example the copies made by Duplicate Scene
		elif eventType == "SceneItemCreated":
			name = data.get("sourceName", "")
			self._newSource = (name, time.monotonic())
			# Translators: announced when a source is added to a scene; {source} is its name
			ui.message(_("{source} added").format(source=name))
		elif eventType == "SceneItemRemoved":
			# Translators: announced when a source is removed from a scene; {source} is its name
			ui.message(_("{source} removed").format(source=data.get("sourceName", "")))
		elif eventType == "SceneItemListReindexed":
			# The focused source moved up or down. Qt rebuilds the rows without a focus event,
			# so wait for it, take the new row as NVDA's focus, then say where it is now.
			core.callLater(150, self._afterReindex, data.get("sceneName"))
		elif eventType == "StudioModeStateChanged":
			# Translators: announced when Studio Mode is turned on or off
			ui.message(_("Studio Mode on") if data.get("studioModeEnabled") else _("Studio Mode off"))
		elif eventType == "CurrentPreviewSceneChanged" and automationId(focus) != SCENES_LIST:
			# Translators: announced in Studio Mode when another scene is put in the preview; {scene} is its name
			ui.message(_("Preview: {scene}").format(scene=data.get("sceneName", "")))

	def _afterReindex(self, sceneName):
		# NVDA's focus may already be a dead row, so look at UI Automation's focus.
		focus = self._adoptRealFocus(SOURCES_LIST)
		if not focus:
			return
		name = self._rawName(focus)
		names = [item.get("sourceName") for item in self._sceneItems(sceneName)]
		if name in names:
			# Translators: position of a source after moving it; {number} of {total}
			ui.message(_("{number} of {total}").format(number=names.index(name) + 1, total=len(names)))

	def _adoptRealFocus(self, aid):
		"""If UI Automation's focused element has this AutomationId, makes it NVDA's focus without speaking it.
		Used when OBS rebuilds a list under the focus, which leaves NVDA on a dead object."""
		try:
			handler = UIAHandler.handler
			element = handler.clientObject.GetFocusedElementBuildCache(handler.baseCacheRequest)
			if not element:
				return None
			obj = UIA(UIAElement=element)
			if automationId(obj) != aid:
				return None
			api.setFocusObject(obj)
			api.setNavigatorObject(obj)
			return obj
		except Exception:
			log.debugWarning("OBS Access Plus: adopting the focus", exc_info=True)
			return None

	@staticmethod
	def _rawName(obj):
		"""The name OBS gives, without what this add-on adds."""
		try:
			return obj.UIAElement.CurrentName
		except Exception:
			return obj.name

	# ---------- main window: outputs ----------

	def _toggleOutput(self, gesture, buttonSuffix):
		main = self.mainWindowGuard(gesture)
		if not main:
			return
		button = self.pressButton(main, CONTROLS + buttonSuffix)
		if not button:
			# Translators: reported when a control can't be found in the OBS window
			say(_("Button not found. Check that the Controls dock is visible (Docks menu)."))
		elif not self.wsConnected:
			# Without the WebSocket there is no state event, so report what was pressed.
			say(button.name)

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Starts or stops streaming"),
		gesture="kb:NVDA+control+shift+l",
	)
	def script_stream(self, gesture):
		self._toggleOutput(gesture, "streamButton")

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Starts or stops recording"),
		gesture="kb:NVDA+control+shift+e",
	)
	def script_toggleRecording(self, gesture):
		self._toggleOutput(gesture, "recordButton")

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Pauses or resumes the recording"),
		gesture="kb:NVDA+control+shift+k",
	)
	def script_pause(self, gesture):
		main = self.mainWindowGuard(gesture)
		if not main:
			return
		if self.wsConnected:
			status = self.wsRequest("GetRecordStatus")
			if status is not None:
				if not status.get("outputActive"):
					# Translators: reported when pausing is asked for but nothing is being recorded
					say(_("Not recording"))
					return
				self.wsRequest("ToggleRecordPause")
				return
		button = self.pressButton(main, CONTROLS + "pauseRecordButton")
		if not button:
			say(_("Not recording"))
		elif not self.wsConnected:
			say(button.name)

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Opens the settings"),
		gesture="kb:NVDA+control+shift+o",
	)
	def script_openSettings(self, gesture):
		main = self.mainWindowGuard(gesture)
		if main and not self.pressButton(main, CONTROLS + "settingsButton"):
			say(_("Button not found. Check that the Controls dock is visible (Docks menu)."))

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Opens the YouTube Manage Broadcast dialog"),
		gesture="kb:NVDA+control+shift+y",
	)
	def script_manageBroadcast(self, gesture):
		main = self.mainWindowGuard(gesture)
		if main and not self.pressButton(main, CONTROLS + "broadcastButton"):
			# Translators: reported when there is no Manage Broadcast button
			say(_("Manage Broadcast is not available. Connect a YouTube account in Settings, Stream."))

	# ---------- main window: status ----------

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Reports the recording status and time"),
		gesture="kb:NVDA+control+e",
	)
	def script_recordStatus(self, gesture):
		main = self.mainWindowGuard(gesture)
		if not main:
			return
		status = self.wsRequest("GetRecordStatus")
		if status is not None:
			if not status.get("outputActive"):
				say(_("Not recording"))
			elif status.get("outputPaused"):
				# Translators: recording status; {time} is the recorded time
				say(_("Recording paused at {time}").format(time=cleanTimecode(status.get("outputTimecode"))))
			else:
				# Translators: recording status; {time} is the recorded time
				say(_("Recording, {time}").format(time=cleanTimecode(status.get("outputTimecode"))))
			return
		label = self.find(main, STATUS + "recordFrame.recordTime")
		say(label.name if label else _("Button not found. Check that the Controls dock is visible (Docks menu)."))

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Reports the streaming status, time and dropped frames"),
		gesture="kb:NVDA+control+l",
	)
	def script_streamStatus(self, gesture):
		main = self.mainWindowGuard(gesture)
		if not main:
			return
		status = self.wsRequest("GetStreamStatus")
		if status is not None:
			if not status.get("outputActive"):
				# Translators: reported when the stream is off
				say(_("Not streaming"))
				return
			total = status.get("outputTotalFrames") or 0
			skipped = status.get("outputSkippedFrames") or 0
			percent = (100.0 * skipped / total) if total else 0.0
			if status.get("outputReconnecting"):
				# Translators: stream status while reconnecting; {time} is the stream time
				text = _("Reconnecting, {time}").format(time=cleanTimecode(status.get("outputTimecode")))
			else:
				# Translators: stream status; {time} is the stream time
				text = _("Streaming, {time}").format(time=cleanTimecode(status.get("outputTimecode")))
			# Translators: dropped frame count in the stream status; {count} frames, {percent} percent
			text += ", " + _("{count} dropped frames ({percent:.1f}%)").format(count=skipped, percent=percent)
			say(text)
			return
		label = self.find(main, STATUS + "streamFrame.streamTime")
		say(label.name if label else _("Button not found. Check that the Controls dock is visible (Docks menu)."))

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Reports CPU usage, frame rate and skipped frames"),
		gesture="kb:NVDA+control+h",
	)
	def script_stats(self, gesture):
		main = self.mainWindowGuard(gesture)
		if not main:
			return
		stats = self.wsRequest("GetStats")
		if stats is not None:
			# Translators: performance report. {cpu} percent, {fps} frames per second, {render} and {encode} skipped frame counts
			say(_("CPU {cpu:.1f}%, {fps:.0f} FPS, {render} frames missed due to rendering lag, {encode} skipped due to encoding lag").format(
				cpu=stats.get("cpuUsage", 0.0),
				fps=stats.get("activeFps", 0.0),
				render=stats.get("renderSkippedFrames", 0),
				encode=stats.get("outputSkippedFrames", 0),
			))
			return
		parts = [label.name for label in (
			self.find(main, STATUS + "cpuFrame.cpuUsage"),
			self.find(main, STATUS + "fpsFrame.fpsCurrent"),
		) if label]
		say(", ".join(parts))

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Reports whether the add-on is connected to the OBS WebSocket server"),
		gesture="kb:NVDA+control+w",
	)
	def script_wsStatus(self, gesture):
		if self.wsConnected:
			# Translators: WebSocket status
			say(_("Connected to OBS WebSocket. Automatic announcements are on."))
		elif self.ws and not self.ws.enabledInObs:
			# Pressed on purpose: offer to turn it on even after "Don't ask again".
			self.offerWebSocket()
		elif self._enabledThisSession:
			# Translators: WebSocket status after turning it on, before OBS was restarted
			say(_("The WebSocket server is turned on but OBS has not started it yet. Close OBS and open it again."))
		else:
			# Translators: WebSocket status when connecting failed; {error} is the reason
			say(_("Not connected to OBS WebSocket: {error}").format(error=(self.ws.lastError if self.ws else "") or "?"))
			if self.ws:
				self.ws.reconnectNow()

	# ---------- main window: focus ----------

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Moves focus to the Scenes, Sources, Controls, Audio Mixer or Scene Transitions dock, or to the Preview"),
		gestures=[f"kb:NVDA+shift+{i}" for i in range(1, 7)],
	)
	def script_focusDock(self, gesture):
		main = self.mainWindowGuard(gesture)
		if not main:
			return
		key = gesture.mainKeyName
		target = None
		if key == "1":
			target = self.find(main, SCENES_LIST)
		elif key == "2":
			target = self.find(main, SOURCES_LIST)
			if target:
				target.setFocus()
				# Without a selected source, Remove, Copy and the toolbar act on nothing; select the focused one.
				core.callLater(150, self._selectFocusedSource)
				return
		elif key == "3":
			target = self.find(main, CONTROLS + "streamButton")
		elif key == "4":
			dock = self.find(main, MIXER_DOCK)
			target = self.find(dock, className="VolumeSlider")
		elif key == "5":
			# Qt can't put the focus on this combo box through UI Automation (it lands on the dock),
			# so focus the Duration box after it and go back one with Shift+Tab.
			duration = self.find(main, TRANSITION_DURATION)
			if duration and self.find(main, TRANSITIONS):
				self._quietFocus = (TRANSITION_DURATION, time.monotonic())
				duration.setFocus()
				core.callLater(80, keyboardHandler.KeyboardInputGesture.fromName("shift+tab").send)
				return
		elif key == "6":
			target = self.find(main, PREVIEW)
		if target:
			target.setFocus()
			# OBS doesn't always tell screen readers that the focus moved (the Preview never does).
			core.callLater(150, self._announceRealFocus)
		else:
			# Translators: reported when a dock is hidden
			say(_("That dock is not visible. Turn it on from the Docks menu."))

	def _announceRealFocus(self):
		"""If UI Automation's focus differs from NVDA's, tell NVDA."""
		try:
			handler = UIAHandler.handler
			element = handler.clientObject.GetFocusedElementBuildCache(handler.baseCacheRequest)
			if not element:
				return
			obj = UIA(UIAElement=element)
			if not self._sameElement(obj, api.getFocusObject()):
				eventHandler.queueEvent("gainFocus", obj)
		except Exception:
			log.debugWarning("OBS Access Plus: focus check", exc_info=True)

	def _selectFocusedSource(self):
		focus = api.getFocusObject()
		if automationId(focus) != SOURCES_LIST or focus.role != R.LISTITEM:
			return
		try:
			if not focus.UIAElement.GetCurrentPropertyValue(UIA_SelectionItemIsSelectedPropertyId):
				pattern = focus.UIAElement.GetCurrentPattern(UIAHandler.UIA_SelectionItemPatternId)
				pattern.QueryInterface(UIAHandler.IUIAutomationSelectionItemPattern).Select()
		except Exception:
			log.debugWarning("OBS Access Plus: selecting the source", exc_info=True)

	@script(
		category=category,
		# Translators: input gesture description
		description=_("In the Sources list, shows or hides the focused source"),
		gesture="kb:NVDA+control+shift+v",
	)
	def script_toggleSourceVisibility(self, gesture):
		focus = api.getFocusObject()
		if automationId(focus) != SOURCES_LIST or focus.role != R.LISTITEM:
			# Translators: said when the show/hide command is pressed outside the Sources list
			say(_("Move to a source in the Sources list first: NVDA+Shift+2."))
			return
		if not self.wsConnected:
			say(_("This command needs the OBS WebSocket server. Turn it on in Tools, WebSocket Server Settings."))
			return
		self._forgetState()
		scene = self._sourcesScene()
		item = self._sceneItem(self._rawName(focus))
		if not item:
			# Translators: said when the focused source can't be found, for example inside a group
			say(_("Can't change this source. Sources inside a group are not supported yet."))
			return
		self.wsRequest("SetSceneItemEnabled", {
			"sceneName": scene, "sceneItemId": item["sceneItemId"], "sceneItemEnabled": not item.get("sceneItemEnabled", True),
		})
		# The SceneItemEnableStateChanged event announces the result.

	# ---------- menus ----------

	@script(gestures=["kb:applications", "kb:shift+f10"])
	def script_contextMenu(self, gesture):
		gesture.send()
		core.callLater(200, self._enterOpenMenu)

	def _enterOpenMenu(self):
		"""OBS's pop-up menus open with nothing chosen, so NVDA says nothing until Down is pressed.
		When one is open and the focus is not in it yet, move to its first item, as Windows menus do."""
		if automationId(api.getFocusObject()).startswith("OBSApp.QMenu"):
			return
		try:
			handler = UIAHandler.handler
			client = handler.clientObject
			menu = client.GetRootElement().FindFirst(
				UIAHandler.TreeScope_Children, client.CreatePropertyCondition(UIA_AutomationIdPropertyId, "OBSApp.QMenu"),
			)
		except Exception:
			return
		if menu:
			keyboardHandler.KeyboardInputGesture.fromName("downArrow").send()

	# ---------- main window: audio mixer ----------

	def _mixerSource(self, gesture):
		main = self.mainWindowGuard(gesture)
		if not main:
			return None, None
		index = int(gesture.mainKeyName) - 1
		sources = self.mixerSources(main)
		if index >= len(sources):
			# Translators: reported when there is no mixer source with that number
			say(_("No audio source {number}").format(number=index + 1))
			return None, None
		return sources[index]

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Moves focus to the volume slider of mixer source 1 to 9"),
		gestures=[f"kb:NVDA+control+{i}" for i in range(1, 10)],
	)
	def script_focusMixerSource(self, gesture):
		name, control = self._mixerSource(gesture)
		if not control:
			return
		slider = self.find(control, className="VolumeSlider")
		if slider:
			slider.setFocus()

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Mutes or unmutes mixer source 1 to 9"),
		gestures=[f"kb:NVDA+control+shift+{i}" for i in range(1, 10)],
	)
	def script_toggleMute(self, gesture):
		name, control = self._mixerSource(gesture)
		if not control:
			return
		if self.wsRequest("ToggleInputMute", {"inputName": name}) is not None:
			return  # the InputMuteStateChanged event announces the result
		aid = automationId(control)
		for button in self.find(control, aid + ".QPushButton", findAll=True):
			if button.name:  # the named one is the mute button; the other is monitoring
				button.doAction()
				core.callLater(150, self._reportMuteButton, button, name)
				return

	def _reportMuteButton(self, button, name):
		try:
			# Read the live toggle state; the object's cached states are from before the press.
			muted = button.UIAElement.GetCurrentPropertyValue(UIA_ToggleStatePropertyId) == 1
		except Exception:
			return
		say((_("{source} muted") if muted else _("{source} unmuted")).format(source=name))

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Reports every mixer source with its volume and mute state"),
		gesture="kb:NVDA+control+x",
	)
	def script_audioSummary(self, gesture):
		main = self.mainWindowGuard(gesture)
		if not main:
			return
		parts = []
		for name, control in self.mixerSources(main):
			volume = self.wsRequest("GetInputVolume", {"inputName": name})
			mute = self.wsRequest("GetInputMute", {"inputName": name})
			if volume is not None and mute is not None:
				db = volume.get("inputVolumeDb", 0.0)
				level = "-inf dB" if db is None or db < -100 else f"{db:.1f} dB"
				muted = mute.get("inputMuted")
			else:
				label = self.find(control, automationId(control) + ".volLabel")
				level = label.name if label else ""
				muted = False
				for button in self.find(control, automationId(control) + ".QPushButton", findAll=True):
					if button.name:
						muted = controlTypes.State.CHECKED in button.states
			# Translators: mixer summary entry; {source} name, {level} volume, {state} muted or on
			parts.append(_("{source}: {state}, {level}").format(
				source=name,
				# Translators: state of a source in the mixer summary
				state=_("muted") if muted else _("on"),
				level=level,
			))
		# Translators: reported when the mixer has no sources
		say(". ".join(parts) if parts else _("No audio sources"))

	# ---------- main window: Tab order in the audio mixer ----------
	# OBS's focus chain loops inside the mixer: Tab after the last source goes back to the
	# first source instead of on to the Scenes dock. The add-on walks the mixer itself.

	def mixerTabOrder(self, main):
		order = []
		for name, control in self.mixerSources(main):
			aid = automationId(control)
			for item in (self.find(control, aid + ".VolumeName"), self.find(control, className="VolumeSlider")):
				if item:
					order.append(item)
			order.extend(self.find(control, aid + ".QPushButton", findAll=True))
		# Two toolbar buttons share this ID: "N hidden" (often unavailable) and "Options".
		order.extend(self.find(main, MIXER_DOCK + ".AudioMixer.QToolBar.QPushButton", findAll=True))
		# Unavailable controls can't take the focus.
		return [item for item in order if controlTypes.State.UNAVAILABLE not in item.states]

	def _sameElement(self, a, b):
		try:
			return bool(UIAHandler.handler.clientObject.CompareElements(a.UIAElement, b.UIAElement))
		except Exception:
			return False

	def _mixerTab(self, gesture, step):
		focus = api.getFocusObject()
		if isinstance(focus, ScheduledTime):
			# App module scripts run before the focus object's, so pass Tab on to the date and time box.
			focus.script_moveSection(gesture)
			return
		if not automationId(focus).startswith(MIXER_DOCK + "."):
			gesture.send()
			return
		main = self.mainWindow()
		order = self.mixerTabOrder(main) if main else []
		if not order:
			gesture.send()
			return
		index = next((i for i, item in enumerate(order) if self._sameElement(item, focus)), None)
		if index is None:
			# On the mixer's scroll area or another stop OBS adds: start at the first or last item.
			target = order[0] if step > 0 else order[-1]
		elif 0 <= index + step < len(order):
			target = order[index + step]
		elif step > 0:
			# Past the end of the mixer: go on to the Scenes dock, as Tab would after the last dock.
			target = self.find(main, SCENES_LIST)
		else:
			# Before the start of the mixer: back to the last button of the Controls dock.
			target = self.find(main, CONTROLS + "settingsButton")
		if target:
			target.setFocus()
		else:
			gesture.send()

	@script(gesture="kb:tab")
	def script_mixerTab(self, gesture):
		self._mixerTab(gesture, 1)

	@script(gesture="kb:shift+tab")
	def script_mixerShiftTab(self, gesture):
		self._mixerTab(gesture, -1)

	# ---------- main window: scenes ----------

	def _switchScene(self, gesture, step):
		main = self.mainWindowGuard(gesture)
		if not main:
			return
		sceneList = self.wsRequest("GetSceneList")
		if sceneList is None:
			# Translators: reported when a command needs the WebSocket server
			say(_("This command needs the OBS WebSocket server. Turn it on in Tools, WebSocket Server Settings."))
			return
		# The WebSocket lists scenes bottom to top; the Scenes dock shows them top to bottom.
		names = [s["sceneName"] for s in reversed(sceneList.get("scenes", []))]
		if not names:
			return
		current = sceneList.get("currentProgramSceneName")
		index = names.index(current) if current in names else -1
		target = names[(index + step) % len(names)]
		if len(names) == 1:
			# Translators: reported when there is only one scene; {scene} is its name
			say(_("Only one scene: {scene}").format(scene=target))
			return
		self.wsRequest("SetCurrentProgramScene", {"sceneName": target})

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Switches to the next scene; in the YouTube broadcast dialog, chooses the next existing broadcast"),
		gesture="kb:NVDA+control+shift+n",
	)
	def script_nextItem(self, gesture):
		if self.youtubeDialog():
			self._moveBroadcast(1)
		else:
			self._switchScene(gesture, 1)

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Switches to the previous scene; in the YouTube broadcast dialog, chooses the previous existing broadcast"),
		gesture="kb:NVDA+control+shift+b",
	)
	def script_previousItem(self, gesture):
		if self.youtubeDialog():
			self._moveBroadcast(-1)
		else:
			self._switchScene(gesture, -1)

	@script(
		category=category,
		# Translators: input gesture description
		description=_("In Studio Mode, does the transition: the preview scene goes live"),
		gesture="kb:NVDA+control+shift+t",
	)
	def script_studioTransition(self, gesture):
		main = self.mainWindowGuard(gesture)
		if not main:
			return
		if self.wsConnected:
			if not self._studioMode():
				# Translators: said when the transition key is pressed outside Studio Mode
				say(_("Studio Mode is off. Turn it on with the Studio Mode button in the Controls dock."))
				return
			self.wsRequest("TriggerStudioModeTransition")
			return
		for button in self.find(main, STUDIO_MIDDLE + "QPushButton", findAll=True):
			if button.name == "Transition":
				button.doAction()
				# Translators: said after pressing Transition without the WebSocket, which would announce the new scene
				say(_("Transition"))
				return
		say(_("Studio Mode is off. Turn it on with the Studio Mode button in the Controls dock."))

	# ---------- YouTube broadcast dialog ----------

	def youtubeDialog(self):
		return self.foregroundWithId(YT_DIALOG)

	def broadcastLabels(self, dialog):
		"""The existing broadcasts; only present while the Select Existing Broadcast tab is shown."""
		return [
			label for label in self.find(dialog, className="ClickableLabel", findAll=True)
			if ".ytEventList." in automationId(label)
		]

	def _moveBroadcast(self, step):
		dialog = self.youtubeDialog()
		if not dialog:
			return
		labels = self.broadcastLabels(dialog)
		if not labels:
			# Translators: reported when the existing broadcast list is empty or not shown
			say(_("No broadcasts listed. Open the Select Existing Broadcast tab first."))
			return
		self._broadcastIndex = max(0, min(len(labels) - 1, self._broadcastIndex + step))
		label = labels[self._broadcastIndex]
		leftClick(label)
		self._chosenBroadcast = label.name.split("\n")[0].strip()
		# Translators: reported when a broadcast is chosen; {number}, {total}, {name}
		text = _("{number} of {total}: {name}").format(
			number=self._broadcastIndex + 1, total=len(labels), name=" ".join(label.name.split()),
		)
		# The click moves the focus and NVDA announces that; speak after it so it isn't cut off.
		core.callLater(300, say, text)

	@script(
		category=category,
		# Translators: input gesture description
		description=_("In the YouTube broadcast dialog, presses the create, schedule or select button, or says what is missing"),
		gesture="kb:NVDA+control+shift+enter",
	)
	def script_confirmBroadcast(self, gesture):
		dialog = self.youtubeDialog()
		button = self.find(dialog, YT_DIALOG + ".widget.saveButton") if dialog else None
		if not button:
			# Translators: said when the YouTube dialog command is pressed elsewhere
			say(_("This command works in the YouTube broadcast dialog."))
			return
		if controlTypes.State.UNAVAILABLE not in button.states:
			if self.broadcastLabels(dialog):
				self._pendingBroadcast = ("select", self._chosenBroadcast)
			else:
				titles = [box for box in self.find(dialog, className="QLineEdit", findAll=True) if automationId(box).endswith(".title")]
				self._pendingBroadcast = ("create", (titles[0].value or "") if titles else "")
			self._pendingSince = time.monotonic()
			# Translators: said while OBS talks to YouTube; OBS's own message wrongly says it is creating a broadcast even when selecting one
			say(_("{button}. Please wait, talking to YouTube.").format(button=button.name))
			button.doAction()
			return
		if self.broadcastLabels(dialog):
			# Translators: explains why the select button is unavailable
			say(_("{button} is unavailable. Choose a broadcast first with NVDA+Control+Shift+N.").format(button=button.name))
		else:
			# Translators: explains why the create button is unavailable
			say(_("{button} is unavailable. Fill in the title and answer the question: Is this video made for kids?").format(button=button.name))

	# ---------- Settings window ----------

	@script(
		category=category,
		# Translators: input gesture description
		description=_("In the Settings window, presses Apply: saves the changes and keeps Settings open"),
		gesture="kb:NVDA+control+shift+a",
	)
	def script_applySettings(self, gesture):
		dialog = self.foregroundWithId(SETTINGS)
		if not dialog:
			# Translators: said when the Apply command is pressed outside the Settings window
			say(_("This command works in the OBS Settings window."))
			return
		buttons = self.find(dialog, className="QPushButton", findAll=True)
		apply = next((b for b in buttons if (b.name or "").replace("&", "").strip() == "Apply"), None)
		if not apply:
			# The button box holds OK, Cancel and Apply, in that order.
			boxButtons = [b for b in buttons if ".buttonBox." in automationId(b)]
			apply = boxButtons[-1] if len(boxButtons) == 3 else None
		if not apply:
			say(_("Button not found."))
		elif controlTypes.State.UNAVAILABLE in apply.states:
			# Translators: said when Apply is pressed but no setting has changed
			say(_("Nothing to apply: no setting has changed."))
		else:
			apply.doAction()
			# Translators: said after the settings were applied
			say(_("Settings applied"))

	@script(
		category=category,
		# Translators: input gesture description
		description=_("Turns the add-on's help for Settings and other controls on or off"),
		gesture="kb:NVDA+control+shift+d",
	)
	def script_toggleDescriptions(self, gesture):
		section = config.conf["obsAccessPlus"]
		section["describeControls"] = not section["describeControls"]
		if section["describeControls"]:
			# Translators: said when control help is turned on
			say(_("Help for controls on"))
		else:
			# Translators: said when control help is turned off
			say(_("Help for controls off"))

	# ---------- reporting a problem ----------

	def _repoUrl(self):
		try:
			url = addonHandler.getCodeAddon().manifest.get("url") or ""
		except Exception:
			url = ""
		return url.rstrip("/") if url.startswith("https://github.com/") else REPO_URL

	def _describeObject(self, obj):
		"""One line about a control, without its value when it is a text field (it could be a stream key or password)."""
		states = obj.states
		parts = [obj.role.displayString]
		if obj.name:
			parts.append(f"name={obj.name!r}")
		textField = obj.role in (R.EDITABLETEXT, R.DOCUMENT, R.PASSWORDEDIT) or controlTypes.State.PROTECTED in states \
			or controlTypes.State.EDITABLE in states
		if textField:
			parts.append("value=(not included)")
		else:
			try:
				value = obj.value
			except Exception:
				value = None
			if value:
				parts.append(f"value={value[:80]!r}")
		parts.append(f"id={automationId(obj) or '-'}")
		parts.append(f"class={self._className(obj) or obj.windowClassName or '-'}")
		return ", ".join(parts)

	def _recentAddonErrors(self, limit=5):
		"""The add-on's latest warnings and errors from the NVDA log (only entries that mention it)."""
		try:
			import globalVars
			path = globalVars.appArgs.logFileName
			with open(path, "r", encoding="utf-8", errors="replace") as f:
				text = f.read()[-400000:]
		except Exception:
			return []
		entries = re.split(r"\n(?=(?:ERROR|WARNING|DEBUGWARNING|CRITICAL|INFO|DEBUG|IO|INPUT|EXCEPTION) - )", text)
		found = []
		for entry in entries:
			if not entry.startswith(("ERROR", "WARNING", "DEBUGWARNING", "CRITICAL", "EXCEPTION")):
				continue
			if any(mark in entry for mark in ("OBS Access Plus", "obsAccessPlus", "appModules.obs64", "AppModule(obs64")):
				found.append(entry.strip()[:1500])
		return found[-limit:]

	def bugReport(self):
		import buildVersion
		import winVersion
		try:
			addonVersion = addonHandler.getCodeAddon().version
		except Exception:
			addonVersion = "?"
		if self.wsConnected:
			wsState = "connected"
		elif self.ws and not self.ws.enabledInObs:
			wsState = "server off in OBS"
		else:
			wsState = "not connected: " + ((self.ws.lastError if self.ws else "") or "?")
		lines = [
			f"OBS Access Plus {addonVersion}",
			f"NVDA {buildVersion.version}",
			f"OBS Studio {self.productVersion or '?'}",
			f"Windows {winVersion.getWinVer()}",
			f"WebSocket: {wsState}",
			f"Help for controls: {'on' if config.conf['obsAccessPlus']['describeControls'] else 'off'}",
			"",
			"Focused control, then the controls that hold it:",
		]
		obj = api.getFocusObject()
		for _step in range(6):
			if obj is None or obj == api.getDesktopObject():
				break
			try:
				lines.append("- " + self._describeObject(obj))
			except Exception:
				lines.append("- (could not be read)")
			obj = obj.parent
		errors = self._recentAddonErrors()
		lines.append("")
		if errors:
			lines.append("Recent add-on errors and warnings from the NVDA log:")
			lines.extend(errors)
		else:
			lines.append("No add-on errors in the NVDA log.")
		report = "\n".join(lines)
		# Keep the Windows user name out of the report: it is in every path under the user's folders.
		for variable in ("LOCALAPPDATA", "APPDATA", "USERPROFILE"):
			folder = os.environ.get(variable)
			if folder:
				report = report.replace(folder, f"%{variable}%")
		return report

	@script(
		category=category,
		# Translators: input gesture description
		description=_(
			"Copies details for a bug report (versions, the focused control, recent add-on errors) to the clipboard; "
			"pressed twice, also opens the page to report the problem"
		),
		gesture="kb:NVDA+control+shift+i",
	)
	def script_bugReport(self, gesture):
		report = self.bugReport()
		if scriptHandler.getLastScriptRepeatCount() == 0:
			api.copyToClip(report)
			# Translators: said after the bug report details were copied
			say(_("Details for a bug report copied. Press twice quickly to open the page where you report the problem."))
			return
		from urllib.parse import urlencode
		# Addresses much longer than about 8000 characters are refused; the clipboard keeps the whole report.
		body = report
		query = urlencode({"template": "01-bug_report.yaml", "diagnostics": body})
		while len(query) > 7000:
			body = body[: int(len(body) * 0.8)]
			query = urlencode({"template": "01-bug_report.yaml", "diagnostics": body + "\n(cut; paste the full report from the clipboard)"})
		# Translators: said when the bug report page is opened
		say(_("Opening the bug report page in your browser. The details are filled in, and also on the clipboard."))
		try:
			os.startfile(f"{self._repoUrl()}/issues/new?{query}")
		except OSError:
			log.error("OBS Access Plus: could not open the bug report page", exc_info=True)

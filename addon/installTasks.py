# -*- coding: utf-8 -*-
# OBS Access Plus, an NVDA add-on for OBS Studio
# Copyright (C) 2026 Muhammad Furqan
# Runs when the add-on is installed: offers to turn on OBS's WebSocket server.
# This file is covered by the GNU General Public License.

import importlib.util
import os

import addonHandler
import gui
import wx
from logHandler import log

addonHandler.initTranslation()


def _wsConfig():
	path = os.path.join(os.path.dirname(__file__), "appModules", "obsAccessLib", "wsConfig.py")
	spec = importlib.util.spec_from_file_location("obsAccessPlus_wsConfig", path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def onInstall():
	try:
		wsConfig = _wsConfig()
		if wsConfig.isEnabled():
			return
	except Exception:
		log.error("OBS Access Plus: could not read the WebSocket settings", exc_info=True)
		return
	answer = gui.messageBox(
		# Translators: asked when the add-on is installed and OBS's WebSocket server is off
		_(
			"This add-on works best with OBS's WebSocket server turned on. It then announces stream, recording, "
			"scene and mute changes by itself, even when OBS is in the background, and switches scenes and mutes "
			"sources directly.\n\n"
			"The server is off in OBS by default. Turn it on now? The add-on changes only that setting, in OBS's own "
			"WebSocket settings file; the server stays protected by a password."
		),
		# Translators: title of the question asked when the add-on is installed
		_("OBS Access Plus"),
		wx.YES_NO | wx.ICON_QUESTION,
	)
	if answer != wx.YES:
		return
	try:
		wsConfig.enable()
	except OSError:
		log.error("OBS Access Plus: could not write the WebSocket settings", exc_info=True)
		gui.messageBox(
			# Translators: shown when the WebSocket settings file could not be written
			_("Could not change the setting. Turn it on in OBS: Tools menu, WebSocket Server Settings, Enable WebSocket server."),
			_("OBS Access Plus"),
			wx.OK | wx.ICON_ERROR,
		)
		return
	if wsConfig.obsRunning():
		gui.messageBox(
			# Translators: shown after turning the WebSocket server on while OBS is open
			_("Done. OBS is open: close it and open it again to start the WebSocket server."),
			_("OBS Access Plus"),
			wx.OK | wx.ICON_INFORMATION,
		)

# -*- coding: utf-8 -*-
# OBS Access Plus, an NVDA add-on for OBS Studio
# Copyright (C) 2026 Muhammad Furqan
# Turns on OBS's WebSocket server by editing obs-websocket's own settings file.
# This file is covered by the GNU General Public License.
#
# How obs-websocket 5.x uses the file (src/Config.cpp):
# - it reads config.json once, when OBS starts, and does not write it when OBS closes;
# - a missing file means defaults: server off, port 4455, password required, and a password is generated.
# So an edit made while OBS is closed is used at its next start; one made while it runs is used after a restart.
# Only OBS's WebSocket Server Settings dialog writes the file while OBS runs (when OK is pressed).

import json
import os
import secrets
import string

KEY_ENABLED = "server_enabled"


def configDir():
	return os.path.join(os.environ.get("APPDATA", ""), "obs-studio", "plugin_config", "obs-websocket")


def configPath():
	return os.path.join(configDir(), "config.json")


def obsInstalled():
	"""OBS keeps its settings in %APPDATA%\\obs-studio once it has been run."""
	return os.path.isdir(os.path.join(os.environ.get("APPDATA", ""), "obs-studio"))


def _read():
	try:
		with open(configPath(), "r", encoding="utf-8") as f:
			data = json.load(f)
		return data if isinstance(data, dict) else None
	except (OSError, ValueError):
		return None


def isEnabled():
	data = _read()
	return bool(data and data.get(KEY_ENABLED) is True)


def _newPassword():
	# Same length and letters as the passwords obs-websocket generates.
	letters = string.ascii_letters + string.digits
	return "".join(secrets.choice(letters) for _ in range(16))


def enable():
	"""Sets server_enabled in obs-websocket's config.json, keeping every other setting.

	Creates the file, with a new password, if obs-websocket has not made one yet.
	Raises OSError if the file can't be written.
	"""
	data = _read() or {}
	data[KEY_ENABLED] = True
	if not isinstance(data.get("server_port"), int) or data["server_port"] <= 0:
		data["server_port"] = 4455
	if not isinstance(data.get("auth_required"), bool):
		data["auth_required"] = True
	if data["auth_required"] and not data.get("server_password"):
		data["server_password"] = _newPassword()
	# Without this, obs-websocket would treat the file as new and could replace the password.
	data["first_load"] = False
	data.setdefault("alerts_enabled", False)
	os.makedirs(configDir(), exist_ok=True)
	temp = configPath() + ".tmp"
	with open(temp, "w", encoding="utf-8") as f:
		json.dump(data, f, indent=4)
	os.replace(temp, configPath())


def obsRunning():
	"""True when obs64.exe or obs32.exe is running."""
	import ctypes
	from ctypes import wintypes

	TH32CS_SNAPPROCESS = 0x2

	class PROCESSENTRY32W(ctypes.Structure):
		_fields_ = [
			("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
			("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
			("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
			("szExeFile", ctypes.c_wchar * 260),
		]

	kernel32 = ctypes.windll.kernel32
	kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
	snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
	if not snapshot or snapshot == wintypes.HANDLE(-1).value:
		return False
	try:
		entry = PROCESSENTRY32W()
		entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
		found = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
		while found:
			if entry.szExeFile.lower() in ("obs64.exe", "obs32.exe"):
				return True
			found = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
	finally:
		kernel32.CloseHandle(snapshot)
	return False

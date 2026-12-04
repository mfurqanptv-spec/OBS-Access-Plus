# -*- coding: utf-8 -*-
# OBS Access Plus, an NVDA add-on for OBS Studio
# Copyright (C) 2026 Muhammad Furqan
# Keeps an obs-websocket connection alive in the background.
# This file is covered by the GNU General Public License.

import threading

from . import obsws

RETRY_SECONDS = 5


class Connection:
	"""Connects to OBS using the settings OBS itself stores, and reconnects when the connection drops.

	onEvent(eventType, eventData) is called from a background thread.
	"""

	def __init__(self, onEvent):
		self.onEvent = onEvent
		self.client = None
		self.lastError = None
		self.enabledInObs = False
		self._stop = threading.Event()
		self._wake = threading.Event()
		self._thread = threading.Thread(target=self._run, name="obsAccessPlus-websocket", daemon=True)
		self._thread.start()

	@property
	def connected(self):
		return bool(self.client and self.client.connected)

	def _run(self):
		while not self._stop.is_set():
			if not self.connected:
				self._tryConnect()
			self._wake.wait(RETRY_SECONDS)
			self._wake.clear()

	def _tryConnect(self):
		enabled, port, password = obsws.readObsConfig()
		self.enabledInObs = enabled
		if not enabled:
			self.lastError = "disabled"
			return
		client = obsws.Client(port=port, password=password, onEvent=self._dispatch, onClose=self._onClose)
		try:
			client.connect()
		except Exception as e:
			self.lastError = str(e) or e.__class__.__name__
			try:
				client.close()
			except Exception:
				pass
			return
		self.lastError = None
		self.client = client

	def _dispatch(self, eventType, eventData):
		if eventType == "ExitStarted":
			return
		self.onEvent(eventType, eventData)

	def _onClose(self):
		self._wake.set()

	def request(self, requestType, data=None, timeout=3.0):
		client = self.client
		if not client or not client.connected:
			raise obsws.OBSWSError("not connected")
		return client.request(requestType, data, timeout)

	def reconnectNow(self):
		self._wake.set()

	def stop(self):
		self._stop.set()
		self._wake.set()
		client = self.client
		self.client = None
		if client:
			client.close()

# -*- coding: utf-8 -*-
# OBS Access Plus, an NVDA add-on for OBS Studio
# Copyright (C) 2026 Muhammad Furqan
# Minimal obs-websocket v5 client using only the Python standard library.
# This file is covered by the GNU General Public License.

import base64
import hashlib
import json
import os
import socket
import struct
import threading
import uuid

# Event subscription bit flags (obs-websocket v5 EventSubscription)
SUB_GENERAL = 1 << 0
SUB_CONFIG = 1 << 1
SUB_SCENES = 1 << 2
SUB_INPUTS = 1 << 3
SUB_TRANSITIONS = 1 << 4
SUB_FILTERS = 1 << 5
SUB_OUTPUTS = 1 << 6
SUB_SCENE_ITEMS = 1 << 7
SUB_MEDIA_INPUTS = 1 << 8
SUB_VENDORS = 1 << 9
SUB_UI = 1 << 10

DEFAULT_SUBS = SUB_GENERAL | SUB_SCENES | SUB_INPUTS | SUB_OUTPUTS | SUB_UI | SUB_SCENE_ITEMS


class OBSWSError(Exception):
	pass


def readObsConfig():
	"""Reads port and password from OBS's own obs-websocket config file.

	Returns (enabled, port, password or None).
	"""
	path = os.path.join(os.environ.get("APPDATA", ""), "obs-studio", "plugin_config", "obs-websocket", "config.json")
	try:
		with open(path, "r", encoding="utf-8") as f:
			cfg = json.load(f)
	except (OSError, ValueError):
		return False, 4455, None
	password = cfg.get("server_password") if cfg.get("auth_required") else None
	return bool(cfg.get("server_enabled")), int(cfg.get("server_port") or 4455), password


class Client:
	"""Blocking websocket client with a background reader thread.

	onEvent(eventType, eventData) is called from the reader thread.
	onClose() is called from the reader thread when the connection drops.
	"""

	def __init__(self, host="127.0.0.1", port=4455, password=None, subscriptions=DEFAULT_SUBS, onEvent=None, onClose=None):
		self.host = host
		self.port = port
		self.password = password
		self.subscriptions = subscriptions
		self.onEvent = onEvent
		self.onClose = onClose
		self.sock = None
		self._sendLock = threading.Lock()
		self._pending = {}
		self._pendingLock = threading.Lock()
		self._reader = None
		self.connected = False
		self._buf = b""

	# --- low level websocket ---

	def _recvExact(self, n):
		while len(self._buf) < n:
			chunk = self.sock.recv(65536)
			if not chunk:
				raise OBSWSError("connection closed")
			self._buf += chunk
		data, self._buf = self._buf[:n], self._buf[n:]
		return data

	def _sendFrame(self, opcode, payload):
		header = bytes([0x80 | opcode])
		length = len(payload)
		if length < 126:
			header += bytes([0x80 | length])
		elif length < 65536:
			header += bytes([0x80 | 126]) + struct.pack("!H", length)
		else:
			header += bytes([0x80 | 127]) + struct.pack("!Q", length)
		mask = os.urandom(4)
		masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
		with self._sendLock:
			self.sock.sendall(header + mask + masked)

	def _recvFrame(self):
		"""Returns (opcode, payload) for a complete message."""
		message = b""
		msgOpcode = None
		while True:
			b1, b2 = self._recvExact(2)
			fin = b1 & 0x80
			opcode = b1 & 0x0F
			length = b2 & 0x7F
			if length == 126:
				length = struct.unpack("!H", self._recvExact(2))[0]
			elif length == 127:
				length = struct.unpack("!Q", self._recvExact(8))[0]
			if b2 & 0x80:
				mask = self._recvExact(4)
				payload = bytes(b ^ mask[i % 4] for i, b in enumerate(self._recvExact(length)))
			else:
				payload = self._recvExact(length)
			if opcode == 0x9:  # ping
				self._sendFrame(0xA, payload)
				continue
			if opcode == 0xA:  # pong
				continue
			if opcode == 0x8:  # close
				return 0x8, payload
			if opcode != 0x0:
				msgOpcode = opcode
			message += payload
			if fin:
				return msgOpcode, message

	def _sendJson(self, obj):
		self._sendFrame(0x1, json.dumps(obj).encode("utf-8"))

	def _recvJson(self):
		opcode, payload = self._recvFrame()
		if opcode == 0x8:
			raise OBSWSError("server closed connection")
		return json.loads(payload.decode("utf-8"))

	# --- connection ---

	def connect(self, timeout=3.0):
		self.sock = socket.create_connection((self.host, self.port), timeout=timeout)
		key = base64.b64encode(os.urandom(16)).decode()
		request = (
			"GET / HTTP/1.1\r\n"
			f"Host: {self.host}:{self.port}\r\n"
			"Upgrade: websocket\r\n"
			"Connection: Upgrade\r\n"
			f"Sec-WebSocket-Key: {key}\r\n"
			"Sec-WebSocket-Version: 13\r\n"
			"Sec-WebSocket-Protocol: obswebsocket.json\r\n"
			"\r\n"
		)
		self.sock.sendall(request.encode())
		response = b""
		while b"\r\n\r\n" not in response:
			chunk = self.sock.recv(4096)
			if not chunk:
				raise OBSWSError("handshake failed")
			response += chunk
		head, _, rest = response.partition(b"\r\n\r\n")
		self._buf = rest
		if b" 101 " not in head.split(b"\r\n")[0]:
			raise OBSWSError("handshake rejected")
		hello = self._recvJson()
		if hello.get("op") != 0:
			raise OBSWSError("expected Hello")
		identify = {"rpcVersion": 1, "eventSubscriptions": self.subscriptions}
		auth = hello["d"].get("authentication")
		if auth:
			if not self.password:
				raise OBSWSError("password required")
			secret = base64.b64encode(hashlib.sha256((self.password + auth["salt"]).encode()).digest()).decode()
			identify["authentication"] = base64.b64encode(hashlib.sha256((secret + auth["challenge"]).encode()).digest()).decode()
		self._sendJson({"op": 1, "d": identify})
		reply = self._recvJson()
		if reply.get("op") != 2:
			raise OBSWSError("identify failed")
		self.sock.settimeout(None)
		self.connected = True
		self._reader = threading.Thread(target=self._readLoop, name="obsws-reader", daemon=True)
		self._reader.start()

	def _readLoop(self):
		try:
			while True:
				msg = self._recvJson()
				op = msg.get("op")
				d = msg.get("d", {})
				if op == 5 and self.onEvent:
					try:
						self.onEvent(d.get("eventType"), d.get("eventData") or {})
					except Exception:
						pass
				elif op == 7:
					with self._pendingLock:
						slot = self._pending.get(d.get("requestId"))
					if slot:
						slot["response"] = d
						slot["event"].set()
		except Exception:
			pass
		finally:
			self.connected = False
			with self._pendingLock:
				for slot in self._pending.values():
					slot["event"].set()
			try:
				self.sock.close()
			except Exception:
				pass
			if self.onClose:
				try:
					self.onClose()
				except Exception:
					pass

	def close(self):
		self.onClose = None
		if self.sock:
			try:
				self._sendFrame(0x8, struct.pack("!H", 1000))
			except Exception:
				pass
			try:
				self.sock.shutdown(socket.SHUT_RDWR)
				self.sock.close()
			except Exception:
				pass
		self.connected = False

	def request(self, requestType, data=None, timeout=3.0):
		"""Sends a request and waits for its response. Returns responseData (dict).

		Raises OBSWSError if the request fails or times out.
		"""
		if not self.connected:
			raise OBSWSError("not connected")
		requestId = uuid.uuid4().hex
		slot = {"event": threading.Event(), "response": None}
		with self._pendingLock:
			self._pending[requestId] = slot
		try:
			body = {"requestType": requestType, "requestId": requestId}
			if data:
				body["requestData"] = data
			self._sendJson({"op": 6, "d": body})
			if not slot["event"].wait(timeout) or slot["response"] is None:
				raise OBSWSError("no response")
			resp = slot["response"]
			status = resp.get("requestStatus", {})
			if not status.get("result"):
				raise OBSWSError(status.get("comment") or "request failed (%s)" % status.get("code"))
			return resp.get("responseData") or {}
		finally:
			with self._pendingLock:
				self._pending.pop(requestId, None)

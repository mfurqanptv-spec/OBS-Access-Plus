"""Builds the .nvda-addon package without SCons or gettext, for quick local builds.

The official build is `scons` (see the GitHub workflow); this script reads the same buildVars.py,
manifest template, readme and style sheet, so both make the same package.

usage: python tools/build.py [outDir]
"""

import array
import ast
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import buildVars  # noqa: E402
import markdown  # noqa: E402

info = buildVars.addon_info
outDir = sys.argv[1] if len(sys.argv) > 1 else ROOT
os.makedirs(outDir, exist_ok=True)
addonDir = os.path.join(ROOT, "addon")


def manifest(template, fields):
	with open(os.path.join(ROOT, template), encoding="utf-8") as f:
		return f.read().format(**fields)


def readmeHtml():
	with open(os.path.join(ROOT, "readme.md"), encoding="utf-8") as f:
		body = markdown.markdown(f.read(), extensions=buildVars.markdownExtensions)
	title = f"{info['addon_summary']} {info['addon_version']}"
	return "\n".join((
		"<!DOCTYPE html>",
		'<html lang="en">',
		"<head>",
		'<meta charset="UTF-8">',
		'<meta name="viewport" content="width=device-width, initial-scale=1.0">',
		'<link rel="stylesheet" type="text/css" href="../style.css" media="screen">',
		f"<title>{title}</title>",
		"</head>\n<body>",
		body,
		"</body>\n</html>",
	))


def parsePo(path):
	"""Returns {msgid: msgstr} for the translated, non-fuzzy entries of a .po file."""
	entries, msgid, msgstr, section, fuzzy = {}, None, None, None, False

	def flush():
		if msgid is not None and msgstr and not fuzzy:
			entries[msgid] = msgstr

	with open(path, encoding="utf-8") as f:
		for line in f:
			line = line.strip()
			if line.startswith("#,") and "fuzzy" in line:
				fuzzy = True
			elif line.startswith("msgid "):
				flush()
				msgid, msgstr, section, fuzzy = ast.literal_eval(line[6:]), None, "id", fuzzy
			elif line.startswith("msgstr "):
				msgstr, section = ast.literal_eval(line[7:]), "str"
			elif line.startswith('"'):
				if section == "id":
					msgid += ast.literal_eval(line)
				elif section == "str":
					msgstr += ast.literal_eval(line)
			elif not line:
				flush()
				msgid, msgstr, section, fuzzy = None, None, None, False
	flush()
	return entries


def moBytes(entries):
	"""GNU .mo file contents for {msgid: msgstr} (the header entry, msgid "", included)."""
	keys = sorted(entries)
	ids = b"".join(k.encode("utf-8") + b"\0" for k in keys)
	strs = b"".join(entries[k].encode("utf-8") + b"\0" for k in keys)
	offsets, idPos, strPos = [], 0, 0
	for k in keys:
		i, s = k.encode("utf-8"), entries[k].encode("utf-8")
		offsets.append((idPos, len(i), strPos, len(s)))
		idPos += len(i) + 1
		strPos += len(s) + 1
	start = 7 * 4 + 16 * len(keys)
	koffsets, voffsets = [], []
	for i0, il, s0, sl in offsets:
		koffsets += [il, start + i0]
		voffsets += [sl, start + len(ids) + s0]
	header = array.array("i", [0x950412DE, 0, len(keys), 7 * 4, 7 * 4 + len(keys) * 8, 0, 0])
	return header.tobytes() + array.array("i", koffsets).tobytes() + array.array("i", voffsets).tobytes() + ids + strs


fields = {k: v for k, v in info.items()}
target = os.path.join(outDir, f"{info['addon_name']}-{info['addon_version']}.nvda-addon")
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
	z.writestr("manifest.ini", manifest("manifest.ini.tpl", fields))
	z.writestr(f"doc/{buildVars.baseLanguage}/readme.html", readmeHtml())
	z.write(os.path.join(ROOT, "style.css"), "doc/style.css")
	for root, dirs, files in os.walk(addonDir):
		dirs[:] = [d for d in dirs if d != "__pycache__"]
		rel = os.path.relpath(root, addonDir).replace("\\", "/")
		for name in files:
			if name.endswith((".pyc", ".pyo", ".mo", ".pot")):
				continue
			arc = name if rel == "." else f"{rel}/{name}"
			if name == "nvda.po":
				entries = parsePo(os.path.join(root, name))
				z.writestr(arc[:-3] + ".mo", moBytes(entries))
				lang = rel.split("/")[1]
				translated = {k: entries.get(info[k], info[k]) for k in ("addon_summary", "addon_description", "addon_changelog")}
				z.writestr(f"locale/{lang}/manifest.ini", manifest("manifest-translated.ini.tpl", translated))
				continue
			z.write(os.path.join(root, name), arc)
print(target)

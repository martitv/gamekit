"""git clean filter for game/project.godot.

Removes per-person editor state before it is staged, so people without the
optional Godot MCP plugin never get a missing autoload or plugin error.
Configured by `gk setup` (filter.gklocal.clean). Reads stdin, writes stdout.
"""
import re
import sys

text = sys.stdin.buffer.read().decode("utf-8")
text = re.sub(r'^GDAIMCPRuntime=.*\n', "", text, flags=re.M)
text = re.sub(r'^\[autoload\]\n+(?=\[|\Z)', "", text, flags=re.M)
text = re.sub(r',\s*"res://addons/gdai-mcp-plugin-godot/plugin\.cfg"', "", text)
text = re.sub(r'"res://addons/gdai-mcp-plugin-godot/plugin\.cfg",\s*', "", text)
sys.stdout.buffer.write(text.encode("utf-8"))

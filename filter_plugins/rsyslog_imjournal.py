"""Manage parameters on the distribution's existing imjournal module load."""

import re
from collections.abc import Callable, Iterator
from pathlib import PurePosixPath

# Quoted values and comments may contain parentheses.
_TOKEN = r"""(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\#[^\n]*|[^)"'\#])"""
_FLAGS = re.IGNORECASE | re.MULTILINE
_MODULE = re.compile(r"^[ \t]*module\s*\((?P<body>" + _TOKEN + r"*)\)", _FLAGS)
_GLOBAL = re.compile(r"^[ \t]*global\s*\((?P<body>" + _TOKEN + r"*)\)", _FLAGS)
_PARAMETER = re.compile(r"""\#[^\n]*|([\w.]+)\s*=\s*(["'])(.*?)\2""")


def _setting(body: str, name: str, value: str) -> str:
    """Reconstruct the original parameter before applying the requested override."""
    # Also recognise the markers written by earlier releases for FSync.
    body = re.sub(rf'\n       {name}="[^"\n]*" # jomrr\.rsyslog\n', "", body, count=1)
    quoted = r"""(["'][^\n]*?["'])"""
    original = rf'"[^"\n]*" # jomrr\.rsyslog {name} {quoted}\n'
    body = re.sub(original, r"\1", body, count=1)
    if not value:
        return body
    for setting in _PARAMETER.finditer(body):
        if setting[1] and setting[1].lower() == name.lower():
            if setting[3] == value or (name == "FSync" and setting[3].lower() == value):
                return body
            start, end = setting.start(2), setting.end()
            replacement = f'"{value}" # jomrr.rsyslog {name} {body[start:end]}\n'
            return body[:start] + replacement + body[end:]
    return body + f'\n       {name}="{value}" # jomrr.rsyslog\n'


def _parameters(body: str) -> dict[str, str]:
    """Read quoted parameters while ignoring commented examples."""
    return {match[1].lower(): match[3] for match in _PARAMETER.finditer(body) if match[1]}


def _journal_modules(config: str) -> Iterator[re.Match[str]]:
    for module in _MODULE.finditer(config):
        if _parameters(module["body"]).get("load") == "imjournal":
            yield module


def _cursor_path(value: str, config: str) -> str:
    if PurePosixPath(value).is_absolute():
        return value
    for setting in _GLOBAL.finditer(config):
        directory = _parameters(setting["body"]).get("workdirectory")
        if directory and PurePosixPath(directory).is_absolute():
            return str(PurePosixPath(directory, value))
    legacy = re.search(r"^[ \t]*\$WorkDirectory[ \t]+(/[^\s#]+)", config, _FLAGS)
    if legacy:
        return str(PurePosixPath(legacy[1], value))
    raise ValueError(f"Relative journal StateFile {value!r} needs an absolute workDirectory")


class FilterModule:
    """Expose the journal configuration filters to Ansible."""

    @staticmethod
    def state_file(config: str) -> str:
        """Return the StateFile parameter of the active imjournal module."""
        module = next(_journal_modules(config), None)
        return _parameters(module["body"]).get("statefile", "") if module else ""

    @classmethod
    def cursor_move(cls, config: str, target: str) -> dict[str, str]:
        """Resolve paths only when switching between two configured cursors."""
        previous = cls.state_file(config)
        if not previous or not target or previous == target:
            return {}
        return {
            "source": _cursor_path(previous, config),
            "destination": _cursor_path(target, config),
        }

    @staticmethod
    def imjournal_settings(config: str, durable: bool, state_file: str = "") -> str:
        """Change only the active module that loads imjournal."""
        module = next(_journal_modules(config), None)
        if module:
            updated = _setting(module["body"], "FSync", "on" if durable else "")
            updated = _setting(updated, "StateFile", state_file)
            return config[:module.start("body")] + updated + config[module.end("body"):]
        if durable or state_file:
            raise ValueError("Expected an active imjournal module in /etc/rsyslog.conf")
        return config

    @classmethod
    def filters(cls) -> dict[str, Callable[..., str | dict[str, str]]]:
        """Register the role's Jinja filters."""
        return {
            "rsyslog_imjournal_settings": cls.imjournal_settings,
            "rsyslog_imjournal_fsync": cls.imjournal_settings,
            "rsyslog_imjournal_statefile": cls.state_file,
            "rsyslog_imjournal_cursor_move": cls.cursor_move,
        }

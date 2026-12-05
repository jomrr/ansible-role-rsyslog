"""Set FSync on the distribution's imjournal load, preserving its other settings."""

import re
from collections.abc import Callable

# Quoted values and comments may contain parentheses.
_TOKEN = r"""(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\#[^\n]*|[^)"'\#])"""
_MODULE = re.compile(r"^[ \t]*module\s*\((?P<body>" + _TOKEN + r"*)\)", re.I | re.M)
_PARAMETER = re.compile(r"""\#[^\n]*|([\w.]+)\s*=\s*(["'])(.*?)\2""")
_INSERT = '\n       FSync="on" # jomrr.rsyslog\n'
_OVERRIDE = re.compile(r""""on" \# jomrr\.rsyslog FSync (["']\w+["'])\n""")


def _sync_setting(body: str, setting: re.Match[str] | None, durable: bool) -> str:
    """Restore the administrator's original value when the override is removed."""
    if not durable:
        return _OVERRIDE.sub(r"\1", body.replace(_INSERT, "", 1), count=1)
    if setting is None:
        return body + _INSERT
    if setting[3].lower() == "on":
        return body
    start, end = setting.start(2), setting.end()
    return body[:start] + '"on" # jomrr.rsyslog FSync ' + body[start:end] + "\n" + body[end:]


class FilterModule:
    """Expose the Red Hat journal configuration editor to Ansible."""

    @staticmethod
    def imjournal_fsync(config: str, durable: bool) -> str:
        """Change only the active module that loads imjournal."""
        for module in _MODULE.finditer(config):
            body = module["body"]
            params = {m[1].lower(): m for m in _PARAMETER.finditer(body) if m[1]}
            if "load" in params and params["load"][3] == "imjournal":
                updated = _sync_setting(body, params.get("fsync"), durable)
                return config[:module.start("body")] + updated + config[module.end("body"):]
        if durable:
            raise ValueError("Expected an active imjournal module in /etc/rsyslog.conf")
        return config

    @classmethod
    def filters(cls) -> dict[str, Callable[[str, bool], str]]:
        """Register the role's Jinja filter."""
        return {"rsyslog_imjournal_fsync": cls.imjournal_fsync}

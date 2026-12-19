"""Loads every file in config/*.yaml. Use:  cfg("settings.search.linkedin_pages").

First part of the path is the file name (settings, skills, filters, templates, sites).
A missing key raises a clear error instead of silently using a hidden default.
"""
import yaml

from jobbot.paths import CONFIG_DIR

_cache = {}


def _file(name):
    if name not in _cache:
        path = CONFIG_DIR / f"{name}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Missing config file: {path}")
        _cache[name] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return _cache[name]


def cfg(path):
    name, *keys = path.split(".")
    node = _file(name)
    for k in keys:
        if not isinstance(node, dict) or k not in node:
            raise KeyError(f"Config key not found: {path} (check config/{name}.yaml)")
        node = node[k]
    return node


def reload():
    _cache.clear()

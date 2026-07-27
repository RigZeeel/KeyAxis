#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Regression tests for the JS<->Python bridge surface.

Background
----------
pywebview builds the `window.pywebview.api` object by walking dir(api) and
RECURSING into any non-callable attribute that has a __module__. If the Api
object holds a reference to the pywebview Window, that walk descends into
.NET/WinForms members; comparing one of those (System.Drawing.Rectangle)
against the Api instance raises, `generate_js_object` dies, and the UI shows
"Backend bridge unavailable" with no other symptom. It only bites in a frozen
build, which is exactly when it's hardest to debug.

The rule that keeps us safe: anything the bridge must not touch is named with a
leading underscore, because pywebview skips those.

Run:  python -m pytest tests/ -q      (or plain: python tests/test_bridge.py)
"""
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as keyaxis  # noqa: E402


class Landmine:
    """
    Stands in for the pywebview Window. Anything that inspects or compares it
    blows up - exactly like the .NET Rectangle that caused the real bug.
    """
    __module__ = "landmine"

    def __eq__(self, other):
        raise AssertionError("bridge walked into an attribute it should skip")

    def __hash__(self):
        raise AssertionError("bridge hashed an attribute it should skip")

    def __getattr__(self, name):
        raise AssertionError("bridge introspected %r on a skipped attribute" % name)


def walk_like_pywebview(obj, base_name="", functions=None, seen=None):
    """Faithful copy of pywebview.util.generate_js_object's get_functions()."""
    if seen is None:
        seen = []
    if functions is None:
        functions = {}
    # `obj in seen` is the exact line that raised in the real failure.
    if any(o is obj for o in seen):
        return functions
    seen.append(obj)

    for name in dir(obj):
        full_name = "%s.%s" % (base_name, name) if base_name else name
        if name.startswith("_"):
            continue
        attr = getattr(obj, name)
        if inspect.ismethod(attr):
            functions[full_name] = True
        elif inspect.isclass(attr) or (
            isinstance(attr, object) and not callable(attr)
            and hasattr(attr, "__module__")
        ):
            walk_like_pywebview(attr, full_name, functions, seen)
    return functions


def test_bridge_walk_survives_window_reference():
    """The API walk must not explode when a window is attached."""
    api = keyaxis.Api()
    api._window = Landmine()
    funcs = walk_like_pywebview(api)
    assert funcs, "bridge exposed no methods at all"


def test_core_methods_are_exposed():
    """The methods the UI actually calls must all reach the JS side."""
    api = keyaxis.Api()
    api._window = Landmine()
    exposed = walk_like_pywebview(api)
    required = [
        "status", "connect", "disconnect",
        "start_monitor", "stop_monitor", "live",
        "start_pedals", "stop_pedals", "pedal_state",
        "get_calibration", "save_calibration", "last_key",
        "get_settings", "save_settings", "vigem_available",
        "save_profile", "load_profile", "shutdown",
        "calibration_guard",
    ]
    missing = [m for m in required if m not in exposed]
    assert not missing, "not reachable from JS: %s" % missing


def test_window_is_not_exposed():
    """The window reference must stay private, or the bridge dies when frozen."""
    api = keyaxis.Api()
    assert not hasattr(api, "window"), \
        "Api.window must be named Api._window - see this module's docstring"
    assert hasattr(api, "_window")

    exposed = walk_like_pywebview(api)
    leaked = [k for k in exposed if k.startswith("window")]
    assert not leaked, "window leaked into the bridge: %s" % leaked


def test_writable_paths_are_separate_from_resources():
    """User data must never live in the (deleted-on-exit) PyInstaller bundle."""
    assert keyaxis.resource_path("ui.html").endswith("ui.html")
    for fn in ("calibration.json", "settings.json"):
        assert keyaxis.user_data_path(fn).endswith(fn)
    # Frozen builds must write outside the bundle dir.
    keyaxis._DATA_DIR = None
    try:
        sys.frozen = True
        setattr(sys, "_MEIPASS", os.path.join(os.sep, "bundle", "tmp"))
        data_dir = keyaxis.user_data_dir()
        assert not data_dir.startswith(os.path.join(os.sep, "bundle")), \
            "frozen build would lose user data inside the bundle: %s" % data_dir
    finally:
        for attr in ("frozen", "_MEIPASS"):
            if hasattr(sys, attr):
                delattr(sys, attr)
        keyaxis._DATA_DIR = None


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS  %s" % name)
            except Exception as e:
                failures += 1
                print("FAIL  %s\n      %s" % (name, e))
    print("\n%s" % ("all green" if not failures else "%d failed" % failures))
    sys.exit(1 if failures else 0)

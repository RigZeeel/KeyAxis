#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
keysuppress - swallow specific keys at the OS level (Windows) so a key used as a
pedal doesn't ALSO type its letter while pedals are running.

Uses a WH_KEYBOARD_LL low-level hook on a dedicated daemon thread with its own
message pump. The hook is installed ONCE (lazily) and left running; what it
swallows is controlled by set_suppressed(). To stop suppressing, pass an empty
set. shutdown() removes the hook entirely (call on app exit).

Caveats (by design, documented for the UI):
  * A low-level hook is GLOBAL - it swallows the given virtual-key codes from
    EVERY keyboard while active, not just the magnetic board (Windows can't tell
    us which device a keystroke came from at this layer). That's fine for pedal
    keys you don't type while racing; it's why it's an opt-in toggle and only
    armed while pedals are actually driving.
  * Everything is guarded: if hooks aren't available, calls are no-ops and the
    app keeps working (pedals just also type their letter).
"""
import sys
import threading

_OK = sys.platform == "win32"

if _OK:
    try:
        import ctypes
        from ctypes import wintypes
        _user32 = ctypes.WinDLL("user32", use_last_error=True)
        _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    except Exception:
        _OK = False

if _OK:
    WH_KEYBOARD_LL = 13
    WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x100, 0x101, 0x104, 0x105
    WM_QUIT = 0x0012

    class _KBDLL(ctypes.Structure):
        _fields_ = [
            ("vkCode", wintypes.DWORD),
            ("scanCode", wintypes.DWORD),
            ("flags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG)),
        ]

    _HOOKPROC = ctypes.CFUNCTYPE(
        ctypes.c_long, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

    # argtypes for the calls we use (helps on 64-bit)
    _user32.SetWindowsHookExW.restype = wintypes.HHOOK
    _user32.SetWindowsHookExW.argtypes = [ctypes.c_int, _HOOKPROC,
                                          wintypes.HINSTANCE, wintypes.DWORD]
    _user32.CallNextHookEx.restype = wintypes.LPARAM
    _user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int,
                                       wintypes.WPARAM, wintypes.LPARAM]
    _user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
    _user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG),
                                    wintypes.HWND, wintypes.UINT, wintypes.UINT]
    _user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT,
                                           wintypes.WPARAM, wintypes.LPARAM]

_suppressed = set()
_lock = threading.Lock()
_started = False
_hook_handle = None
_thread = None
_thread_id = None


def available():
    return _OK


def set_suppressed(vks):
    """Set the virtual-key codes to swallow. Empty set => swallow nothing."""
    global _suppressed
    clean = set()
    try:
        for v in (vks or []):
            iv = int(v)
            if iv > 0:
                clean.add(iv)
    except Exception:
        clean = set()
    with _lock:
        _suppressed = clean


if _OK:
    def _proc(nCode, wParam, lParam):
        try:
            if nCode == 0 and wParam in (WM_KEYDOWN, WM_KEYUP,
                                         WM_SYSKEYDOWN, WM_SYSKEYUP):
                kb = ctypes.cast(lParam, ctypes.POINTER(_KBDLL)).contents
                with _lock:
                    hit = kb.vkCode in _suppressed
                if hit:
                    return 1  # swallow: do NOT pass to the rest of the chain
        except Exception:
            pass
        return _user32.CallNextHookEx(None, nCode, wParam, lParam)

    _c_proc = _HOOKPROC(_proc)   # MUST keep a reference alive

    def _run():
        global _hook_handle, _thread_id
        _thread_id = _kernel32.GetCurrentThreadId()
        _hook_handle = _user32.SetWindowsHookExW(
            WH_KEYBOARD_LL, _c_proc,
            _kernel32.GetModuleHandleW(None), 0)
        if not _hook_handle:
            return
        msg = wintypes.MSG()
        # Blocks pumping messages until WM_QUIT is posted to this thread.
        while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            _user32.TranslateMessage(ctypes.byref(msg))
            _user32.DispatchMessageW(ctypes.byref(msg))
        if _hook_handle:
            _user32.UnhookWindowsHookEx(_hook_handle)
            _hook_handle = None


def ensure_started():
    """Install the hook thread once. Safe to call repeatedly. No-op if unusable."""
    global _started, _thread
    if not _OK or _started:
        return _started
    try:
        _thread = threading.Thread(target=_run, name="keysuppress",
                                   daemon=True)
        _thread.start()
        _started = True
    except Exception:
        _started = False
    return _started


def shutdown():
    """Remove the hook and stop the thread (call on app exit)."""
    global _started, _thread_id
    set_suppressed([])
    if not _OK or not _started:
        return
    try:
        if _thread_id:
            _user32.PostThreadMessageW(_thread_id, WM_QUIT, 0, 0)
    except Exception:
        pass
    _started = False
    _thread_id = None

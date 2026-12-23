"""Hides the drawing of a window behind a picture of how it looked, so that a change appears at once.

CustomTkinter redraws its widgets one after another. Changing the theme or the language would show
that for about half a second.
"""
import ctypes
from ctypes import wintypes as w

user32, gdi32, dwmapi = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32"), ctypes.WinDLL("dwmapi")

WS_POPUP = 0x80000000
# Layered: the window below is still drawn. The others: no taskbar button, never active, ignores the mouse
WS_EX = 0x80000 | 0x80 | 0x8000000 | 0x20
SW_SHOWNOACTIVATE, GA_ROOT, SRCCOPY, ULW_OPAQUE, WM_NCACTIVATE = 4, 2, 0x00CC0020, 4, 0x86
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_DARK_TITLE_BAR = (20, 19)  # 19 before Windows 10 20H1


def _declare(fn, restype, *argtypes):
    fn.restype, fn.argtypes = restype, argtypes


_INT, _PTR = ctypes.c_int, ctypes.c_void_p
_declare(user32.GetAncestor, w.HWND, w.HWND, w.UINT)
_declare(user32.GetForegroundWindow, w.HWND)
_declare(user32.SendMessageW, ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
_declare(user32.GetDC, w.HDC, w.HWND)
_declare(user32.ReleaseDC, _INT, w.HWND, w.HDC)
_declare(user32.CreateWindowExW, w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, _INT, _INT, _INT, _INT, w.HWND,
         w.HMENU, w.HINSTANCE, w.LPVOID)
_declare(user32.UpdateLayeredWindow, w.BOOL, w.HWND, w.HDC, _PTR, _PTR, w.HDC, _PTR, w.DWORD, _PTR, w.DWORD)
_declare(user32.ShowWindow, w.BOOL, w.HWND, _INT)
_declare(user32.DestroyWindow, w.BOOL, w.HWND)
_declare(gdi32.CreateCompatibleDC, w.HDC, w.HDC)
_declare(gdi32.CreateCompatibleBitmap, w.HBITMAP, w.HDC, _INT, _INT)
_declare(gdi32.SelectObject, w.HGDIOBJ, w.HDC, w.HGDIOBJ)
_declare(gdi32.BitBlt, w.BOOL, w.HDC, _INT, _INT, _INT, _INT, w.HDC, _INT, _INT, w.DWORD)
_declare(gdi32.DeleteObject, w.BOOL, w.HGDIOBJ)
_declare(gdi32.DeleteDC, w.BOOL, w.HDC)
_declare(dwmapi.DwmGetWindowAttribute, ctypes.c_long, w.HWND, w.DWORD, _PTR, w.DWORD)
_declare(dwmapi.DwmSetWindowAttribute, ctypes.c_long, w.HWND, w.DWORD, _PTR, w.DWORD)
_declare(dwmapi.DwmFlush, ctypes.c_long)


def _frame(window):
    return user32.GetAncestor(window.winfo_id(), GA_ROOT)


def set_title_bar(window, dark):
    """Color of the title bar. CustomTkinter hides and shows the whole window for this."""
    hwnd, value = _frame(window), ctypes.c_int(dark)
    for attribute in DWMWA_DARK_TITLE_BAR:
        if dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
            break
    active = user32.GetForegroundWindow() == hwnd
    for state in (not active, active):  # Windows 10 only draws the title bar again when this changes
        user32.SendMessageW(hwnd, WM_NCACTIVATE, state, 0)


def _cover(window):
    """Puts a picture of the window, as it is on the screen now, on top of it. Returns its handle."""
    hwnd, r = _frame(window), w.RECT()
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(r), ctypes.sizeof(r)):
        return None
    width, height = r.right - r.left, r.bottom - r.top
    screen = user32.GetDC(None)
    memory = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateCompatibleBitmap(screen, width, height)
    before = gdi32.SelectObject(memory, bitmap)
    cover = None
    if gdi32.BitBlt(memory, 0, 0, width, height, screen, r.left, r.top, SRCCOPY):
        cover = user32.CreateWindowExW(WS_EX, "Static", None, WS_POPUP, r.left, r.top, width, height, hwnd, None, None, None)
        size, origin = w.SIZE(width, height), w.POINT(0, 0)
        if cover and user32.UpdateLayeredWindow(cover, None, None, ctypes.byref(size), memory, ctypes.byref(origin), 0,
                                                None, ULW_OPAQUE):
            user32.ShowWindow(cover, SW_SHOWNOACTIVATE)
    gdi32.SelectObject(memory, before)
    gdi32.DeleteObject(bitmap)
    gdi32.DeleteDC(memory)
    user32.ReleaseDC(None, screen)
    return cover


class Curtain:
    """close() covers the windows, open() draws everything below and then shows it."""

    def __init__(self, app):
        self.app, self.covers = app, []

    def close(self, windows):
        if self.covers:
            return
        self.covers = [c for c in map(_cover, [x for x in windows if x.winfo_viewable()]) if c]
        if self.covers:
            dwmapi.DwmFlush()  # the covers are on the screen from here on

    def open(self):
        try:
            self.app.update_idletasks()
            if self.covers:
                dwmapi.DwmFlush()
        finally:
            for cover in self.covers:
                user32.DestroyWindow(cover)
            self.covers = []

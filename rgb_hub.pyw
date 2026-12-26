"""RGB Hub: one window for all the RGB lighting in a PC, built on OpenRGB.

Run this file; it starts the OpenRGB server in the openrgb folder by itself.
--minimized starts it in the tray (used when starting with Windows). The window and its libraries
are only loaded when the window is first shown, because they take about four fifths of the memory.
"""
import socket
import sys

import engine as eng
from background import Background

INSTANCE_PORT = 47321  # a second launch connects here to bring the first one to the front
SHOW_REQUEST = b"RGB Hub: show\n"


def claim_single_instance():
    """Returns a listening socket for the first instance. A later one gets None, after asking the
    first to show its window (a socket, because an elevated window ignores normal programs)."""
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        s.bind(("127.0.0.1", INSTANCE_PORT))
        s.listen(4)
        return s
    except OSError:
        s.close()
        try:
            with socket.create_connection(("127.0.0.1", INSTANCE_PORT), timeout=2) as other:
                other.sendall(SHOW_REQUEST)
        except OSError:
            pass
        return None


def accept_show_requests(listener, events):
    """Port scanners and web pages can connect too, so only the exact request counts."""
    while True:
        try:
            conn, _ = listener.accept()
        except OSError:
            return
        with conn:
            try:
                conn.settimeout(1)
                if conn.recv(64) == SHOW_REQUEST:
                    events.put(("show", None))
            except OSError:
                pass


def main():
    eng.clean_environment()
    if eng.START_OPENRGB in sys.argv:  # the elevated helper, see engine.start_openrgb
        eng.start_openrgb(eng.DETECT_NZXT in sys.argv, elevated=True)
        return
    if sys.argv[1:] == ["--check-ui"]:
        # No hardware, settings file or interaction with the running instance.
        try:
            from studio_ui import check_ui
            check_ui()
        except Exception:
            sys.exit(3)
        return
    listener = claim_single_instance()
    if listener is None:
        return
    hidden = "--minimized" in sys.argv
    background = Background()
    background.start(accept_show_requests, listener)
    if hidden and background.cfg["close_to_tray"] and not background.run_until_shown():
        return
    from window import App  # not at the top: see above
    App(background, start_hidden=hidden and not background.cfg["close_to_tray"]).mainloop()


if __name__ == "__main__":
    main()

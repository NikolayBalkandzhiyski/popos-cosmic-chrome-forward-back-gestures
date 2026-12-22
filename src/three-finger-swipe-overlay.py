#!/usr/bin/python3 -I
"""Arrow shown while swiping: fills up, then turns solid once letting go will act."""
import math, os, socket
import cairo, gi
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import GLib, Gtk, GtkLayerShell as Layer

PATH = f"/run/user/{os.getuid()}/three-finger-swipe.sock"
SIZE, RADIUS = 150, 46
ACCENT = (0.39, 0.82, 0.87)


class Arrow(Gtk.Window):
    def __init__(self):
        super().__init__()
        self.progress, self.ready, self.alpha = 0.0, False, 1.0
        self.fade_id = self.idle_id = 0
        self.set_app_paintable(True)
        self.set_visual(self.get_screen().get_rgba_visual())
        self.set_size_request(SIZE, SIZE)
        Layer.init_for_window(self)
        Layer.set_namespace(self, "three-finger-swipe")
        Layer.set_layer(self, Layer.Layer.OVERLAY)
        Layer.set_exclusive_zone(self, -1)
        Layer.set_keyboard_mode(self, Layer.KeyboardMode.NONE)
        self.connect("draw", self.draw)
        # Let clicks pass through to the window below
        self.connect("realize", lambda w: w.input_shape_combine_region(cairo.Region()))

    def stop(self, name):
        if getattr(self, name):
            GLib.source_remove(getattr(self, name))
            setattr(self, name, 0)

    def move_to(self, progress, ready):
        self.stop("fade_id")
        self.stop("idle_id")
        if abs(progress) < 0.12:
            self.hide()
            return
        back = progress > 0
        if not self.get_visible() or back != (self.progress > 0):
            self.hide()
            Layer.set_anchor(self, Layer.Edge.LEFT, back)
            Layer.set_anchor(self, Layer.Edge.RIGHT, not back)
        self.progress, self.ready, self.alpha = progress, ready, 1.0
        self.show()
        self.queue_draw()
        self.idle_id = GLib.timeout_add_seconds(5, self.expire)

    def expire(self):
        self.idle_id = 0
        self.hide()
        return False

    def end(self, done):
        self.stop("idle_id")
        if self.get_visible() and not self.fade_id:
            self.ready = done
            self.fade_id = GLib.timeout_add(16, self.fade, 0.06 if done else 0.14)

    def fade(self, step):
        self.alpha -= step
        if self.alpha <= 0:
            self.fade_id = 0
            self.hide()
            return False
        self.queue_draw()
        return True

    def draw(self, _w, c):
        c.set_operator(cairo.OPERATOR_SOURCE)
        c.set_source_rgba(0, 0, 0, 0)
        c.paint()
        c.set_operator(cairo.OPERATOR_OVER)
        amount, back = min(abs(self.progress), 1.0), self.progress > 0
        slide = 28 * (1 - amount)
        c.translate(SIZE / 2 + (-slide if back else slide), SIZE / 2)
        a = self.alpha
        c.arc(0, 0, RADIUS, 0, 2 * math.pi)
        c.set_source_rgba(*(ACCENT if self.ready else (0.1, 0.1, 0.1)), 0.95 * a if self.ready else 0.8 * a)
        c.fill()
        c.set_line_width(5)
        c.arc(0, 0, RADIUS - 2.5, -math.pi / 2, -math.pi / 2 + 2 * math.pi * amount)
        c.set_source_rgba(*ACCENT, a)
        c.stroke()
        s = -1 if back else 1
        c.set_line_width(7)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.move_to(-18 * s, 0); c.line_to(18 * s, 0)
        c.move_to(4 * s, -15); c.line_to(18 * s, 0); c.line_to(4 * s, 15)
        c.set_source_rgba(*((0.05, 0.05, 0.05) if self.ready else (1, 1, 1)), a)
        c.stroke()
        return False


def main():
    if not Layer.is_supported():
        raise SystemExit("This desktop does not support overlays")
    if os.path.exists(PATH):
        os.unlink(PATH)
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    sock.bind(PATH)
    os.chmod(PATH, 0o600)
    sock.setblocking(False)
    arrow = Arrow()

    def read(*_):
        while True:
            try:
                parts = sock.recv(64).decode().split()
            except BlockingIOError:
                return True
            try:
                if parts[0] == "move":
                    arrow.move_to(float(parts[1]), parts[2] == "1")
                elif parts[0] == "end":
                    arrow.end(parts[1] == "1")
            except (IndexError, ValueError):
                pass

    GLib.io_add_watch(sock.fileno(), GLib.IO_IN, read)
    Gtk.main()


if __name__ == "__main__":
    main()

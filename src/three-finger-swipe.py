#!/usr/bin/python3 -I
"""Three-finger swipe right/left -> Alt+Left/Alt+Right (back/forward)."""
import glob, os, re, socket, subprocess, sys

MIN_DISTANCE = 60      # raise this if swipes trigger too easily
RUNTIME = f"/run/user/{os.getuid()}"
OVERLAY = f"{RUNTIME}/three-finger-swipe.sock"
LINE = re.compile(r"GESTURE_SWIPE_(BEGIN|UPDATE|END)\s+(?:\d+\s+)?\+?[\d.]+s\s+(\d+)\s*(.*)")
DELTA = re.compile(r"(-?[\d.]+)/\s*(-?[\d.]+)")


def events(lines):
    """Yield ('move', progress, ready) while swiping, then ('end', direction or None)."""
    x = y = 0.0
    active = False
    ready = lambda: abs(x) >= MIN_DISTANCE and abs(x) > 2 * abs(y)
    for line in lines:
        m = LINE.search(line)
        if not m:
            continue
        kind, fingers, rest = m.group(1), int(m.group(2)), m.group(3)
        if kind == "BEGIN":
            x = y = 0.0
            active = fingers == 3
        elif kind == "UPDATE" and active:
            d = DELTA.search(rest)
            if d:
                x += float(d.group(1))
                y += float(d.group(2))
                yield "move", (x / MIN_DISTANCE if abs(x) > abs(y) else 0.0), ready()
        elif kind == "END" and active:
            active = False
            ok = "cancelled" not in rest and ready()
            yield "end", (("right" if x > 0 else "left") if ok else None)


sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
sock.setblocking(False)


def show(text):
    """Tell the arrow overlay; the swipe must work even if it isn't running."""
    try:
        sock.sendto(text.encode(), OVERLAY)
    except OSError:
        pass


def send(direction):
    sockets = [s for s in glob.glob(f"{RUNTIME}/wayland-*") if not s.endswith(".lock")]
    if not sockets:
        return
    env = {"XDG_RUNTIME_DIR": RUNTIME, "WAYLAND_DISPLAY": os.path.basename(sorted(sockets)[0]), "PATH": "/usr/bin:/bin"}
    key = "Left" if direction == "right" else "Right"
    r = subprocess.run(["/usr/bin/wtype", "-M", "alt", "-k", key, "-m", "alt"], env=env, capture_output=True, text=True, timeout=5)
    print(f"swipe {direction} -> Alt+{key}" + (f" FAILED: {r.stderr.strip()}" if r.returncode else ""), flush=True)


def main():
    cmd = ["/usr/bin/stdbuf", "-oL", "/usr/bin/libinput", "debug-events", "--device", sys.argv[1]]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
    for event in events(p.stdout):
        if event[0] == "move":
            show(f"move {event[1]:.3f} {int(event[2])}")
            continue
        show(f"end {int(event[1] is not None)}")
        if event[1]:
            try:
                send(event[1])
            except Exception as e:
                print(f"error: {e}", flush=True)
    sys.exit(p.wait() or 1)


if __name__ == "__main__":
    main()

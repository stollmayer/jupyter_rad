#!/usr/bin/env python3
"""
Full-screen loading splash shown while 3D Slicer initialises.

Design
======
This script is launched AFTER xfwm4 is already running (xstartup polls for WM
readiness before starting us).  That means we can simply request
  root.attributes("-fullscreen", True)   →  xfwm4 removes decoration and fills screen
  root.attributes("-topmost",   True)    →  xfwm4 keeps us above every other window
and the WM enforces both continuously.  We do NOT need overrideredirect or a
periodic lift() loop — using them would fight the WM and cause the "can't click
anything" bug (invisible overrideredirect window absorbing all mouse events).

Thread safety
=============
The watcher thread ONLY calls _dismiss.set().  All tkinter calls stay in the
main thread (root.after polls the Event every 250 ms).

Process detection
=================
The actual Slicer executable is /opt/Slicer/bin/SlicerApp-real, NOT Slicer-real.
"""
import os
import subprocess
import sys
import threading
import time

LOG_FILE = "/tmp/slicer_splash.log"
DISPLAY  = os.environ.get("DISPLAY", ":1")


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}\n"
    try:
        with open(LOG_FILE, "a") as fh:
            fh.write(line)
    except Exception:
        pass


log("splash: starting")

try:
    import tkinter as tk
except ImportError:
    log("tkinter not available, exiting")
    sys.exit(0)

# ── Tuning ────────────────────────────────────────────────────────────────────
MIN_HOLD_S         = 20    # unconditional minimum splash duration
RENDER_GRACE_S     = 5     # short wait after window appears so UI finishes painting
MAX_WAIT_S         = 300   # hard ceiling
POLL_PROC_S        = 2     # pgrep poll interval
POLL_WIN_S         = 3     # wmctrl poll interval
WIN_SEARCH_S       = 120   # max time to poll wmctrl once proc is running

# ── Shared state ──────────────────────────────────────────────────────────────
_dismiss = threading.Event()   # watcher sets; main thread polls


# ── Detection helpers (watcher thread only) ───────────────────────────────────

def _wmctrl_visible() -> bool:
    """True if wmctrl sees a window titled '3D Slicer'."""
    try:
        r = subprocess.run(
            ["wmctrl", "-l"],
            capture_output=True, text=True, timeout=4,
            env={**os.environ, "DISPLAY": DISPLAY},
        )
        return "3D Slicer" in r.stdout
    except Exception as exc:
        log(f"wmctrl error: {exc}")
        return False


def _slicer_proc_running() -> bool:
    """True if SlicerApp-real process exists (the actual Slicer executable)."""
    try:
        r = subprocess.run(
            ["pgrep", "-f", "SlicerApp-real"],
            capture_output=True, text=True,
        )
        return bool(r.stdout.strip())
    except Exception as exc:
        log(f"pgrep error: {exc}")
        return False


# ── Splash window ─────────────────────────────────────────────────────────────
# We start AFTER xfwm4 is running, so we can use proper WM-managed fullscreen.
# Do NOT use overrideredirect — it bypasses the WM and makes clicks undeliverable
# to other windows when the window is invisible (covered by xfdesktop).
# Do NOT use a lift() loop — xfwm4 enforces _NET_WM_STATE_ABOVE for us.

root = tk.Tk()
root.withdraw()   # hide while we configure to avoid title-bar flash

sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
log(f"screen {sw}x{sh}")

root.configure(bg="black")
root.title("Loading 3D Slicer")           # set before WM sees the window
root.attributes("-fullscreen", True)       # xfwm4 fills screen, removes decoration
root.attributes("-topmost",    True)       # xfwm4 keeps us above all others

root.deiconify()                          # map the window now (WM applies states)


# ── Layout ────────────────────────────────────────────────────────────────────

col = tk.Frame(root, bg="black")
col.place(relx=0.5, rely=0.5, anchor="center")

tk.Label(
    col, text="3D Slicer",
    font=("DejaVu Sans", 72, "bold"), fg="white", bg="black",
).pack()

tk.Label(
    col, text="Medical Image Computing Platform",
    font=("DejaVu Sans", 18), fg="#888888", bg="black",
).pack(pady=(6, 40))

BAR_W, BAR_H = 440, 7
bar_track = tk.Frame(col, bg="#222222", width=BAR_W, height=BAR_H)
bar_track.pack()
bar_track.pack_propagate(False)
bar_fill = tk.Frame(bar_track, bg="#4a90d9", width=0, height=BAR_H)
bar_fill.place(x=0, y=0, height=BAR_H)

status_var = tk.StringVar(value="Starting up...")
tk.Label(
    col, textvariable=status_var,
    font=("DejaVu Sans", 14), fg="#666666", bg="black",
).pack(pady=(14, 0))


# ── Animated progress bar (main thread) ───────────────────────────────────────

_bar_px   = [0]
_start_ts = time.monotonic()

_PHASES = [
    (0,                "Starting up..."),
    (MIN_HOLD_S * .30, "Loading modules..."),
    (MIN_HOLD_S * .60, "Initialising extensions..."),
    (MIN_HOLD_S * .85, "Almost ready..."),
]


def _tick() -> None:
    elapsed = time.monotonic() - _start_ts
    for t, msg in reversed(_PHASES):
        if elapsed >= t:
            if status_var.get() != msg:
                status_var.set(msg)
            break
    # Asymptotically fill bar, capped at 92%
    frac   = min(1.0 - 1.0 / (1.0 + elapsed / 25.0), 0.92)
    target = int(BAR_W * frac)
    diff   = target - _bar_px[0]
    if diff:
        step = max(1, int(abs(diff) * 0.12))
        _bar_px[0] = max(0, min(BAR_W, _bar_px[0] + (step if diff > 0 else -step)))
        try:
            bar_fill.place(width=_bar_px[0])
        except Exception:
            return
    root.after(40, _tick)


_tick()


# ── Dismiss logic (main thread, poll-based) ───────────────────────────────────

def _finish_ui() -> None:
    log("splash: finish_ui")
    try:
        status_var.set("Launching!")
        bar_fill.configure(bg="#5cb85c")
        bar_fill.place(width=BAR_W)
    except Exception:
        pass


def _poll_dismiss() -> None:
    if _dismiss.is_set():
        _finish_ui()
        root.after(3000, root.quit)   # show green bar for 3s then exit mainloop
    else:
        root.after(250, _poll_dismiss)


root.after(250, _poll_dismiss)


# ── Watcher thread (only sets _dismiss — never touches tkinter) ───────────────

def _watcher() -> None:
    t0 = time.monotonic()

    def elapsed() -> float:
        return time.monotonic() - t0

    def dismiss(reason: str) -> None:
        log(f"splash: dismissing — {reason}")
        _dismiss.set()

    # Phase 1: unconditional minimum hold
    log(f"splash: holding for {MIN_HOLD_S}s")
    time.sleep(MIN_HOLD_S)

    # Phase 2: wait for SlicerApp-real process
    log("splash: waiting for SlicerApp-real process")
    while not _slicer_proc_running():
        if elapsed() > MAX_WAIT_S:
            dismiss("MAX_WAIT_S hit before SlicerApp-real")
            return
        time.sleep(POLL_PROC_S)
    log(f"splash: SlicerApp-real found at t={elapsed():.0f}s")

    # Phase 3: poll wmctrl for the actual window AND watch for early exit
    log("splash: polling wmctrl for 3D Slicer window")
    win_deadline = time.monotonic() + WIN_SEARCH_S
    found_window = False
    while time.monotonic() < win_deadline:
        if elapsed() > MAX_WAIT_S:
            break
        # Slicer closed before its window ever appeared — dismiss immediately
        if not _slicer_proc_running():
            dismiss("SlicerApp-real exited before window appeared")
            return
        if _wmctrl_visible():
            log(f"splash: 3D Slicer window confirmed at t={elapsed():.0f}s")
            found_window = True
            break
        time.sleep(POLL_WIN_S)

    if found_window:
        # Short render grace so the UI finishes painting, then dismiss
        log(f"splash: waiting {RENDER_GRACE_S}s render grace then dismissing")
        time.sleep(RENDER_GRACE_S)
        dismiss("3D Slicer window visible and rendered")
        return

    # Phase 4 (fallback): window never appeared — dismiss when process exits or timeout
    log("splash: window not confirmed, waiting for SlicerApp-real to exit or timeout")
    while _slicer_proc_running():
        if elapsed() > MAX_WAIT_S:
            dismiss("MAX_WAIT_S reached")
            return
        time.sleep(POLL_PROC_S)

    dismiss("SlicerApp-real exited without window appearing")


threading.Thread(target=_watcher, daemon=True).start()

log("splash: entering mainloop")
try:
    root.mainloop()
except Exception as exc:
    log(f"splash: mainloop exception: {exc}")

log("splash: exited")
sys.exit(0)   # destroy X window, release all resources

"""
Headless Slicer extension installer.
Called during Docker image build via:
  xvfb-run /opt/Slicer/Slicer --no-splash --no-main-window \
            --python-script install_slicer_extensions.py

Environment variable:
  SLICER_EXTENSIONS  – comma- or space-separated catalog extension names,
                       e.g. "SlicerIGT SlicerOpenCV"
"""
import os
import sys

extensions_str = os.environ.get("SLICER_EXTENSIONS", "").strip()

# Accept both comma and space-separated lists
extensions = [e.strip() for e in extensions_str.replace(",", " ").split() if e.strip()]

if not extensions:
    print("[slicer-ext] No extensions specified, nothing to do.")
    sys.exit(0)

print(f"[slicer-ext] Extensions to install: {extensions}")

em = slicer.app.extensionsManagerModel()  # noqa: F821  (slicer is injected by Slicer's Python env)
em.interactive = False  # suppress any popup dialogs

failed = []
for ext in extensions:
    print(f"[slicer-ext] Installing: {ext} ...")
    # restart=False: install files without restarting Slicer
    if em.installExtensionFromServer(ext, False):
        print(f"[slicer-ext] OK: {ext}")
    else:
        print(f"[slicer-ext] FAILED: {ext}")
        failed.append(ext)
    # Let Qt flush pending network/IO events between installs
    slicer.app.processEvents()  # noqa: F821

if failed:
    print(f"[slicer-ext] ERROR: Could not install: {', '.join(failed)}")
    sys.exit(1)

print("[slicer-ext] All extensions installed successfully.")
sys.exit(0)

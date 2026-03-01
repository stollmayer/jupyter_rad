# 3D Slicer startup script - runs on application launch
# Configure dark theme and fullscreen

import slicer

# Disable WebEngine to prevent crashes in containerized environments
try:
    # Disable the embedded Chromium browser
    slicer.app.settings().setValue('WebEngine/Enabled', False)
    # Prevent automatic extension catalog loading which uses WebEngine
    slicer.app.settings().setValue('Extensions/ServerUrl', '')
except:
    pass

settings = slicer.app.userSettings()
settings.setValue('Styles/Style', 'Dark Slicer')
settings.sync()  # Force save to disk

# Also try to apply it directly to the application
import qt
# Get available styles
availableStyles = qt.QStyleFactory.keys()

# Try to set Dark Slicer style
if 'Dark Slicer' in availableStyles:
     slicer.app.setStyle('Dark Slicer')

# Apply dark palette programmatically as backup
darkPalette = qt.QPalette()
darkPalette.setColor(qt.QPalette.Window, qt.QColor(53, 53, 53))
darkPalette.setColor(qt.QPalette.WindowText, qt.Qt.white)
darkPalette.setColor(qt.QPalette.Base, qt.QColor(35, 35, 35))
darkPalette.setColor(qt.QPalette.AlternateBase, qt.QColor(53, 53, 53))
darkPalette.setColor(qt.QPalette.ToolTipBase, qt.QColor(25, 25, 25))
darkPalette.setColor(qt.QPalette.ToolTipText, qt.Qt.white)
darkPalette.setColor(qt.QPalette.Text, qt.Qt.white)
darkPalette.setColor(qt.QPalette.Button, qt.QColor(53, 53, 53))
darkPalette.setColor(qt.QPalette.ButtonText, qt.Qt.white)
darkPalette.setColor(qt.QPalette.BrightText, qt.Qt.red)
darkPalette.setColor(qt.QPalette.Link, qt.QColor(42, 130, 218))
darkPalette.setColor(qt.QPalette.Highlight, qt.QColor(42, 130, 218))
darkPalette.setColor(qt.QPalette.HighlightedText, qt.Qt.black)
slicer.app.setPalette(darkPalette)

import qt
mainWindow = slicer.util.mainWindow()
if mainWindow:
     # Maximize the window
     mainWindow.showMaximized()
     # Also try to set it fullscreen (can toggle with F11)
     mainWindow.showFullScreen()  # Uncomment for true fullscreen

# Navigate to the configured default module at startup.
# The HomeModule key in Slicer.ini (Modules/HomeModule) is patched at build time
# via the SLICER_DEFAULT_MODULE build-arg. A QTimer defers the call until after
# the event loop is running, so all modules (including extensions) are ready.
try:
    _default_module = slicer.app.userSettings().value('Modules/HomeModule', 'Welcome')
    if _default_module and _default_module.strip() and _default_module.strip() != 'Welcome':
        def _select_default_module(_mod=_default_module.strip()):
            try:
                slicer.util.selectModule(_mod)
            except Exception as _e:
                print(f'[SlicerRC] Could not switch to default module "{_mod}": {_e}')
        qt.QTimer.singleShot(500, _select_default_module)
except Exception as _e:
    print(f'[SlicerRC] Default module setup error: {_e}')
# JupyterLab + PyTorch + 3D Slicer + VS Code Docker Image

A Docker image combining JupyterLab, PyTorch with CUDA support, 3D Slicer medical
imaging platform, and (optionally) VS Code in a browser-accessible environment with
a VNC desktop.

## Acknowledgements

This project builds upon and integrates several excellent open-source projects:

- **[jupyter-remote-desktop-proxy](https://github.com/jupyterhub/jupyter-remote-desktop-proxy)**: VNC desktop access through Jupyter
- **[PyTorch Docker Images](https://hub.docker.com/r/pytorch/pytorch)**: Official PyTorch base images with CUDA support
- **[3D Slicer](https://www.slicer.org/)**: Open-source medical image computing platform
- **[code-server](https://github.com/coder/code-server)**: VS Code in the browser by Coder

## Features

- **PyTorch 2.3.1** with CUDA 12.1 and cuDNN 8 support
- **JupyterLab 4** with JupyterHub integration
- **Python kernel** always included; **R kernel** optional (see build args)
- **3D Slicer 5.10.0** medical imaging platform with dark theme
- **VS Code** (code-server) optional (see build args)
- **XFCE4 Desktop** accessible via browser, dark theme, pure-black background
- **Loading splash screen** shown while Slicer initialises; auto-dismisses when Slicer is ready and closes when Slicer exits
- **Auto-start 3D Slicer** when the VNC desktop opens
- **Slicer Extensions Catalog** support — bake in extensions at build time
- **Local scripted modules** — bake in custom `.py` modules at build time
- **Configurable default module** — Slicer navigates to a specified module on every start
- **Corporate proxy and CA certificate support**
- **GPU support** for PyTorch and CUDA workloads
- **Common development tools**: vim, nano, git, tmux, htop, and more

## Build Arguments Reference

| Argument | Default | Description |
|---|---|---|
| `INSTALL_R` | `true` | Install R and IRkernel. Set `false` to skip (saves ~15 min). |
| `INSTALL_VSCODE` | `true` | Install code-server and extensions. Set `false` to skip (saves ~8 min). |
| `SLICER_EXTENSIONS` | `""` | Space- or comma-separated catalog extension names to pre-install. |
| `SLICER_DEFAULT_MODULE` | `""` | Module to navigate to automatically on every Slicer start. |
| `LOCAL_MODULES_FOLDER` | `local-modules` | Folder of `.py` scripted modules to bake into Slicer. |
| `LOCAL_SLICER_FOLDER` | `""` | Use a pre-downloaded Slicer instead of downloading at build time. |
| `SLICER_URL` | *(latest release)* | Override the Slicer download URL. |
| `CERTS_FOLDER` | `./certs/` | Folder of `.crt`/`.pem` CA certificates to trust. |
| `http_proxy` / `https_proxy` | `""` | Corporate proxy settings (also `HTTP_PROXY`, `HTTPS_PROXY`, `no_proxy`). |

## Building the Image

### Fast Development Build

Skip R and VS Code to cut build time significantly:

```bash
docker build \
  --build-arg INSTALL_R=false \
  --build-arg INSTALL_VSCODE=false \
  -t jupyter_rad:dev .
```

### Full Production Build

```bash
docker build -t jupyter_rad:latest .
```

### Build with Corporate Proxy

```bash
docker build \
  --build-arg http_proxy=http://proxy.company.com:8080 \
  --build-arg https_proxy=http://proxy.company.com:8080 \
  --build-arg HTTP_PROXY=http://proxy.company.com:8080 \
  --build-arg HTTPS_PROXY=http://proxy.company.com:8080 \
  --build-arg no_proxy=localhost,127.0.0.1 \
  --build-arg NO_PROXY=localhost,127.0.0.1 \
  -t jupyter_rad:latest .
```

### Build with Corporate Certificates

1. Place your `.crt` or `.pem` files in a folder (e.g. `./corporate-certs/`)
2. Pass the folder at build time:

```bash
docker build \
  --build-arg CERTS_FOLDER=./corporate-certs \
  -t jupyter_rad:latest .
```

### Build with a Local 3D Slicer

If Slicer is already downloaded locally (avoids the large download):

1. Extract the archive: `./local-slicer/Slicer-5.10.0-linux-amd64/`
2. Pass the folder:

```bash
docker build \
  --build-arg LOCAL_SLICER_FOLDER=./local-slicer \
  -t jupyter_rad:latest .
```

### Pre-install Extensions from the Slicer Catalog

Bake in extensions from the [Slicer Extensions Catalog](https://extensions.slicer.org/)
at build time. Look up the **exact catalog name** for each extension on
https://extensions.slicer.org/ and provide them as a space- or comma-separated list:

```bash
# Replace with real extension names from https://extensions.slicer.org/
docker build \
  --build-arg SLICER_EXTENSIONS="MyExtension AnotherExtension" \
  -t jupyter_rad:latest .
```

During the build Slicer runs headlessly via `xvfb-run`, calls
`installExtensionFromServer()` for each name, and stores the extensions in
`~/.config/slicer.org/` inside the image.  Their paths are recorded in `Slicer.ini`
so they load on every subsequent start.

> Extension names are **case-sensitive** and must match the catalog exactly (e.g.
> `SlicerIGT`, not `slicerigt`). A wrong name is silently skipped. Network access
> is required — combine with the proxy build-args if needed.

### Set a Default Module at Slicer Startup

Slicer will automatically navigate to the named module 500 ms after its main window
opens. The example below uses `SegmentEditor`, a module that ships with every Slicer
build:

```bash
docker build \
  --build-arg SLICER_DEFAULT_MODULE=SegmentEditor \
  -t jupyter_rad:latest .
```

The name must match the module **exactly** as shown in the Slicer Modules menu
(case-sensitive). A typo is safe — Slicer logs a warning and opens at Welcome.

> **Extension modules**: if the default module comes from a catalog extension, you must
> also include that extension in `SLICER_EXTENSIONS` so it is installed at build time.
> Referencing a module that isn’t installed has no effect.

### Install Local Scripted Modules

Drop custom `.py` scripted modules into `local-modules/` (always present in the repo)
and build — they are picked up automatically:

```bash
cp MyModule.py local-modules/
docker build -t jupyter_rad:latest .
```

Or point to a different folder:

```bash
docker build \
  --build-arg LOCAL_MODULES_FOLDER=./my-modules \
  -t jupyter_rad:latest .
```

Files are copied into `/opt/Slicer/lib/Slicer-*/qt-scripted-modules/` so Slicer
discovers them at startup without any extra configuration.

> Each `.py` file must define a class that inherits from `ScriptedLoadableModule`.

### Full Combined Example

```bash
docker build \
  --build-arg http_proxy=http://proxy.company.com:8080 \
  --build-arg https_proxy=http://proxy.company.com:8080 \
  --build-arg CERTS_FOLDER=./corporate-certs \
  --build-arg LOCAL_SLICER_FOLDER=./local-slicer \
  --build-arg SLICER_EXTENSIONS="MyExtension AnotherExtension" \
  --build-arg LOCAL_MODULES_FOLDER=./my-modules \
  --build-arg SLICER_DEFAULT_MODULE=SegmentEditor \
  -t jupyter_rad:latest .
```

## Running the Container

### Basic

```bash
docker run --rm -it -p 8888:8888 jupyter_rad:latest
```

### With GPU and Shared Memory

```bash
docker run --rm -it \
  --gpus all \
  --shm-size=2g \
  -p 8888:8888 \
  jupyter_rad:latest
```

### Docker Run Flags

| Flag | Purpose |
|---|---|
| `--rm` | Remove the container when it stops |
| `-it` | Interactive terminal (logs + Ctrl-C) |
| `--gpus all` | Enable all GPUs for CUDA workloads |
| `--shm-size=2g` | Increase shared memory (prevents Slicer crashes) |
| `-p 8888:8888` | Expose JupyterLab |

## Accessing the Services

The authentication token is printed when the container starts.

| Service | URL |
|---|---|
| JupyterLab | http://localhost:8888/lab?token=YOUR_TOKEN |
| VNC Desktop | http://localhost:8888/desktop |
| VS Code | http://localhost:8888/vscode *(only if `INSTALL_VSCODE=true`)* |

## Startup Sequence

When the VNC desktop is opened:

1. The X root window is painted solid black immediately.
2. XFCE4 session starts (xfwm4, xfdesktop, panel).
3. Once xfwm4 is ready, a **full-screen black loading splash** appears with a
   progress bar and status messages.
4. 3D Slicer launches in the background.
5. The splash polls `wmctrl` until the 3D Slicer window is confirmed visible, then
   waits a short render grace period and dismisses itself.
6. Slicer remains open after the splash is gone — it is a loading screen, not an overlay.
7. Slicer's window is focused via `wmctrl` after the splash exits.

> **Fallback**: if the window never appears (e.g. Slicer crashes during startup), the
> splash dismisses when the `SlicerApp-real` process exits or after 5 minutes.

Splash activity is logged to `/tmp/slicer_splash.log` inside the container.

## JupyterHub Integration

This image works with [JupyterHub on Kubernetes](https://z2jh.jupyter.org/).
After spawning, users can access:

- **JupyterLab**: `/user/<username>/lab`
- **VNC Desktop**: `/user/<username>/desktop`
- **VS Code**: `/user/<username>/vscode`

## User Configuration

| Setting | Value |
|---|---|
| Username | `jovyan` |
| UID | `1000` |
| GID | `100` (users group) |
| Home | `/home/jovyan` |
| Sudo | Passwordless |

### Pre-configured Features

#### 3D Slicer
- Auto-starts when the VNC desktop opens
- Dark theme pre-configured
- WebEngine disabled (prevents container crashes)
- Full write access to `/opt/Slicer`

#### VS Code *(when `INSTALL_VSCODE=true`)*
- Dark theme pre-configured
- Python and Jupyter extensions installed
- Settings in `~/.local/share/code-server/`

#### XFCE Desktop
- Dark Adwaita theme, pure-black desktop background
- 3D Slicer desktop shortcut

## Development

### Fast Iteration

```bash
# Build without R or VS Code
docker build \
  --build-arg INSTALL_R=false \
  --build-arg INSTALL_VSCODE=false \
  -t jupyter_rad:dev .

# Run
docker run --rm -it --shm-size=2g -p 8888:8888 jupyter_rad:dev
```

### Key Files

| File | Purpose |
|---|---|
| `Dockerfile` | Build definition |
| `start.sh` | Container entrypoint |
| `SlicerRC.py` | Slicer startup script (sets default module) |
| `Slicer.ini` | Slicer preferences (HomeModule patched at build time) |
| `scripts/slicer_splash.py` | Loading splash screen |
| `scripts/install_slicer_extensions.py` | Headless extension installer |
| `jupyter_remote_desktop_proxy/share/xstartup` | VNC session startup |
| `local-modules/` | Drop `.py` scripted modules here to bake them in |
| `code-server-settings.json` | VS Code settings |
| `xfce4-desktop.xml` / `xfce4-xsettings.xml` | Desktop theme |

### Debugging the Splash

```bash
# Read the splash log from a running container
docker exec <container_id> cat /tmp/slicer_splash.log
```

## License

This project maintains the original licenses of its components. See individual component documentation for details.

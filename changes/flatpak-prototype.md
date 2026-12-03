kind: new
reason: direct request to build and exercise a local SlideMage Flatpak prototype

The x86-64 Flatpak uses KDE 6.11 and the PySide BaseApp for Qt WebEngine.
It packages SlideMage, the example project and LaTeX framework, and an
official pinned Claude Code binary. TeX Live is mounted as a shared Flatpak
extension. The app opens project folders through the desktop portal and
uses the bundled framework when an example project is created inside a
folder grant. A local helper keeps the selected project accessible as the
working directory for the embedded Claude Code process and TeX. The app and
its Claude Code hooks share app-private locks when recording reviews on the
document portal.
The prototype build and test commands are documented under `packaging/flatpak/`.

NEW:
- Build and install a local Linux Flatpak prototype with the example project, TeX Live support and the embedded Claude Code terminal.

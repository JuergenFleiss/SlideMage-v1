kind: new
reason: direct request to build and exercise a local SlideMage Flatpak prototype

The x86-64 Flatpak uses KDE 6.11 and the PySide BaseApp for Qt WebEngine.
It packages SlideMage, the example project and LaTeX framework. It does not
ship Claude Code; the Claude plugin provides the CLI. TeX Live is mounted as a
shared Flatpak extension. The app opens project folders through the desktop portal and
uses the bundled framework when an example project is created inside a
folder grant. A local helper keeps the selected project accessible as the
working directory for the embedded Claude Code process and TeX. The app and
its Claude Code hooks share app-private locks when recording reviews on the
document portal.
The prototype build and test commands are documented under `packaging/flatpak/`.

In the Flatpak, projects_folder.py names the projects folder (the default SlideMage folder in the Documents folder, which the manifest grants and which is found as the one ~/*/SlideMage mount, else through Qt, or the one chosen in Settings, kept in config_dir()/projects_folder). cli.py creates the example project there when no project was opened before and asks for another folder when the chosen one is gone. Host paths come from the document portal's user.document-portal.host-path attribute. init_project no longer copies the framework next to a Flatpak project. Tests in test_projects_folder.py.

AI setup's closed boxes and column heads said "(no route installed)" for a side without a route and cut it off in the 480 px popover; ai_setup.py's NO_ROUTE is now "Not installed". In the AI switch, "Install a plugin…" was a text button that squeezed the Local | Cloud segments and was cut off itself in a 380 px assistant; it is now the extension icon with the same tooltip (ai_switch.py).

NEW:
- Build and install a local Linux Flatpak prototype with the example project, TeX Live support and the portal-aware embedded terminal.
- The Flatpak creates the example project in `~/Documents/SlideMage` on first start, with no folder dialog; Settings → General → Projects folder changes the folder through the portal and shows its path on the host.
- The Flatpak build renders the example's previews (Instructor view, English) with the app's own TeX Live and ships them as `example-renders` beside the bundled example; the build runs with HOME and the XDG folders as the app sees them at run time (`~/.var/app/<id>/…`) and without the `SOURCE_DATE_EPOCH` that flatpak-builder sets (it is part of the render key), so the seed counts as current in the installed app and nothing renders on the first start. A failed render fails the build. This x86_64-only module needs the TeX Live extension at build time (copied to `/app/texlive` for the render, then removed); its aarch64 download from Flathub gives HTTP 404 (2026-12-04), so the aarch64 build has no seed yet.

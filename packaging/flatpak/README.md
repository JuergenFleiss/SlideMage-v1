<!-- SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# SlideMage Flatpak prototype

## Build and install

Run these commands from the repository root on x86-64 Linux with `flatpak`, `flatpak-builder`, and a desktop
portal backend. The manifest uses KDE 6.11 and the matching PySide base app for Qt WebEngine. TeX Live is a
shared Freedesktop 25.08 extension. [Flatpak build documentation](https://docs.flatpak.org/en/latest/first-build.html) · [TeX Live extension](https://github.com/flathub/org.freedesktop.Sdk.Extension.texlive#installation)

```sh
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
mkdir -p build/flatpak
flatpak-builder --user --arch=x86_64 --force-clean --install-deps-from=flathub \
  --state-dir=build/flatpak/state --repo=build/flatpak/repo \
  build/flatpak/app packaging/flatpak/io.github.SlideMage.SlideMage.json
flatpak install --user flathub org.freedesktop.Sdk.Extension.texlive//25.08
flatpak remote-add --user --if-not-exists --no-gpg-verify \
  slidemage-local "$(realpath build/flatpak/repo)"
flatpak install --user slidemage-local io.github.SlideMage.SlideMage
```

After rebuilding into the same local repository, run `flatpak update --user io.github.SlideMage.SlideMage`.
Launch it from the desktop or with `flatpak run io.github.SlideMage.SlideMage`.

## Verify the deck workflow

```sh
packaging/flatpak/check-portal.sh
packaging/flatpak/check-tex.sh
```

`check-portal.sh` uses a disposable directory grant to create the bundled example project, edit and preview a
slide through the plugin tool, then reopen the project and clear the review flag. It compiles a small deck
and verifies the edit, image, and resolved citation in the PDF. `check-tex.sh` checks that the installed app
resolves the TeX tools and required files from `/app/texlive`. It then runs
`flatpak run io.github.SlideMage.SlideMage --self-test --compile`, which builds five test PDFs and checks the
included image and resolved citation.

On the first start the app creates the example project `slidemage-example` in `~/Documents/SlideMage` and opens
it; no dialog appears. The Flatpak may write that folder only (`--filesystem=xdg-documents/SlideMage:create`). It also reads the host’s `user-dirs.dirs` (`--filesystem=xdg-config/user-dirs.dirs:ro`), so a localized Documents folder name such as `Dokumente` is found.
**Settings → General → Projects folder → Change…** picks another folder through the desktop portal and shows its
real path on the host. If that folder is gone at the next first start, the picker opens again. To verify the
portal path instead:

1. Select an empty folder in the app with **Open folder…**, leave **Add the manual and sample slides** checked,
   and choose **Create project**.
2. Open `slidemage-manual` in the instructor view. Edit a slide, confirm its preview updates, then choose
   **Compile PDF**. In the exported PDF, check the correlation matrix on **Figureframe** (`1rb`) and the Markowitz
   citation on **Footnotes, sources, citations** (`1nz`).
3. Exit SlideMage, launch it again, and reopen the same project. Confirm the saved edit is present.

## Verify slide translation

The Flatpak does not ship Claude Code. The Claude plugin will install and update the CLI inside the app’s data
directory (pending). The steps below need that plugin-provided CLI.

The launcher sets `$XDG_CONFIG_HOME/claude` as the app-private directory for Claude Code’s settings, login,
and history. For projects opened through the directory picker, Claude Code starts in the selected directory.
Claude Code and TeX use a local helper to recover that working directory if the document portal reports it as
deleted while the files are still accessible.
SlideMage and its hook processes share app-private locks when updating portal projects. Use one installation
at a time for a portal project’s review data because a native SlideMage process uses the project’s own lock file.

1. Open a project through the folder picker. In **Settings → Extensions → Plugins**, install the Claude plugin
   from the catalogue and restart SlideMage to load it.
2. Choose **Cloud · Claude Code** in the assistant and select **Sign in…**. Follow Claude Code’s prompts and
   finish sign-in with your own account. Send a short prompt in the embedded terminal and check that it
   receives a reply.
3. Select a slide with no linked translation and choose **Translate to** the target language. Confirm that the
   prompt appears in the terminal, is editable, and waits for you to press Enter.
4. Submit the prompt. Confirm that Claude reads the selected slide through SlideMage’s MCP tools and creates
   the linked translation. Review the marked edit, compile the translated deck view, and check that the
   translated slide appears in the preview.
5. Type `/exit` in Claude Code and confirm the terminal reports that the process ended. Fully exit SlideMage,
   relaunch it, and reopen the project. Verify that the translation persists and that a new Claude Code session
   starts with the existing login.

## Check effective permissions

```sh
app_id=io.github.SlideMage.SlideMage
flatpak info --user --show-permissions "$app_id"
flatpak override --system --show
flatpak override --system --show "$app_id"
flatpak override --user --show
flatpak override --user --show "$app_id"
flatpak run --command=sh "$app_id" -ec '
  cat /.flatpak-info
  test ! -e "$HOME/.claude"
  test ! -e "$HOME/.claude.json"
'
```

Check that the effective context lists `xdg-documents/SlideMage:create` and the read-only `xdg-config/user-dirs.dirs` as its only filesystem permissions and excludes broad host filesystem and session bus permissions, access to the
host’s Claude configuration, and the `org.freedesktop.Flatpak` host-command service. SlideMage, its plugins,
and any CLI they install have network access and share access to the app’s private files, to `~/Documents/SlideMage`
and to projects granted through the directory picker. [Flatpak sandbox permissions](https://docs.flatpak.org/en/latest/sandbox-permissions.html)

## Distribution

This is a local x86-64 prototype. SlideMage does not redistribute Claude Code. The Claude plugin will download
it from Anthropic into the app’s data directory, where it updates itself. ARM64 builds and Flathub publication
are outside the prototype.

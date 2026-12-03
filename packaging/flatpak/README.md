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

1. Select an empty folder in the app with **Open folder…**, leave **Add the manual and sample slides** checked,
   and choose **Create project**.
2. Open `slidemage-manual` in the instructor view. Edit a slide, confirm its preview updates, then choose
   **Compile PDF**. In the exported PDF, check the correlation matrix on **Figureframe** (`1rb`) and the Markowitz
   citation on **Footnotes, sources, citations** (`1nz`).
3. Exit SlideMage, launch it again, and reopen the same project. Confirm the saved edit is present.

## Verify Claude Code and slide translation

The app ships Anthropic’s native Claude Code 2.1.332. Flatpak Builder checks the download against the SHA-256
from Anthropic’s signed release manifest. Keep `claude-code.json` last in the Flatpak module list so another
module’s debug-info processing cannot alter the installed binary.
[Anthropic binary verification instructions](https://code.claude.com/docs/en/setup#binary-integrity-and-code-signing)

The launcher sets `$XDG_CONFIG_HOME/claude` as the app-private directory for Claude Code’s settings, login,
and history. The CLI opens browser links through the desktop portal.

For projects opened through the directory picker, Claude Code starts in the selected directory. Claude Code
and TeX use a local helper to recover that working directory if the document portal reports it as deleted
while the files are still accessible.
SlideMage and its hook processes share app-private locks when updating portal projects. Use one installation
at a time for a portal project's review data because a native SlideMage process uses the project's own lock file.

```sh
flatpak run --command=claude io.github.SlideMage.SlideMage --version
flatpak run --command=sha256sum io.github.SlideMage.SlideMage /app/bin/claude
```

Compare the reported digest with the `sha256` in [claude-code.json](claude-code.json).

1. Open a project through the folder picker. In **Settings → Extensions → Plugins**, install **Claude 1.6.0**
   from the catalogue and restart SlideMage to load it.
   [Published plugin release](https://github.com/SlideMage/slidemage-plugin-claude/releases/tag/v1.6.0)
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

To inspect login status from a terminal, set the same configuration directory as the desktop launcher. Use
`claude auth login` in place of `claude auth status` to sign in from that terminal.

```sh
flatpak run --command=sh io.github.SlideMage.SlideMage -c '
  export CLAUDE_CONFIG_DIR="$XDG_CONFIG_HOME/claude"
  exec claude auth status
'
```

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

Check that the effective context excludes broad host filesystem and session bus permissions, access to the
host’s Claude configuration, and the `org.freedesktop.Flatpak` host-command service. SlideMage, its plugins,
and the embedded CLI have network access and share access to the app’s private files and to projects granted
through the directory picker. [Flatpak sandbox permissions](https://docs.flatpak.org/en/latest/sandbox-permissions.html)

## Distribution

This is a local x86-64 prototype. The package pins the official binary and disables the CLI updater so version
changes go through a Flatpak rebuild. Review Anthropic’s conditions before distributing a build with Claude Code,
including their Commercial Terms of Service, unmodified binary and authentication requirements, and user billing.
ARM64 and Flathub publication are outside the prototype.
[Anthropic distribution conditions](https://code.claude.com/docs/en/legal-and-compliance#can-customers-offer-claude-code-in-their-products)

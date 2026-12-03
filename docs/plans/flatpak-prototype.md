# SlideMage Flatpak prototype

The prototype is complete when a user can open a project, compile a deck, translate a slide through the embedded Claude Code terminal, review the edit, and compile the result. TeX runs inside the Flatpak, and the Claude plugin provides Claude Code there. The user selects the project folder and decides when to submit each prompt.

## Checkpoint and handoff — 2026-12-03, afternoon

The implementation is on the `flatpak-prototype` branch of the fork `JuergenFleiss/SlideMage-v1`. Use `packaging/flatpak/README.md` for build and install instructions and the acceptance commands.

**State**

- Claude Code is no longer bundled (`0964c6eb`).
- GitHub Actions builds x86-64 and ARM64 on native runners. Both are green (`190d6cdc`); ARM64 wheels exist for lxml, pillow and pymupdf.
- Projects folder (`a92c9727`, `5d00423f`, `93385793`): the permission is `xdg-documents/SlideMage:create`. The first start creates the example project there without a dialog, so there is no folder picker. The app finds the default as the granted mount (`~/*/SlideMage` plus `ismount`), so localized folders such as `~/Dokumente` work without a user-dirs permission. **Settings → General → Projects folder → Change…** picks another folder through the portal and shows its real host path (document-portal xattr). The picker is offered again if the folder is gone.
- Claude plugin (`slidemage-plugin-claude`, branch `feature/flatpak-claude` on the fork `JuergenFleiss/slidemage-plugin-claude`):
  - v1.7.0 (`c43c02f`): in the Flatpak, when no `claude` is found, a card offers **Download Claude Code (400 MB)** from `downloads.claude.ai`. Nothing downloads before the click. The sha256 is checked against Anthropic's manifest. The CLI is installed to `$XDG_DATA_HOME/claude-code/<version>/claude` with a `bin/claude` symlink. Anthropic's own updater is disabled in the sandbox; the plugin checks for updates at most daily, only after the consented install, and a setting turns this off. Outside the Flatpak nothing changes.
  - v1.7.1 (`22298b5`) fixes the clipped card layout and shortens the button label.
  - Plugin suite: 180 passed, 10 failed, 2 skipped. The 10 failures also fail on plugin `origin/main` (outdated fake host and error wording against current SlideMage), so this branch did not cause them.
- End-to-end test, 2026-12-03, CI build `88d83edd` (from `93385793`) in the user installation: plugin 1.7.0 installed from file, the download button worked, and Claude Code 2.1.335 downloaded into the app data folder and ran with SlideMage's MCP tools and hooks in the portal project folder. The login was the app-private one from the morning test (`config/claude` in the app's data dir), not the host's.
- Earlier checks still hold: the translation through plugin 1.6.0 (bundled CLI at the time), the German preview and PDF, `check-tex.sh`, `check-portal.sh`, and the offline bundle export of the old build `4f29602b`. Rollback: that build is still in `.worktrees/flatpak-env/repo` (remote `slidemage-local`).

**Pending**

- First-start test with an empty data folder: example project in `~/Dokumente/SlideMage`, login prompt, 1.7.1 card layout.
- SlideMage's own model dropdown truncates its label ("…nstall a plugin.").
- Decide whether to verify Anthropic's `manifest.json.sig`.
- PRs (SlideMage-v1 `flatpak-prototype` to `main`, plugin `feature/flatpak-claude`) only after the user's OK.

**Flathub**

- The generative-AI policy forbids AI-generated or AI-assisted manifests and AI-opened submission PRs. A submission needs a manifest written and submitted by the maintainer; ours is a reference.
- The guidelines say nothing about plugins downloading binaries at runtime. In this design Flathub hosts nothing proprietary.
- Lesson from the maintainer's other Flathub app (aTrain): reviewers object to automatic large downloads on first start, hence the explicit button.

## 1. Compile a real deck

Start a `flatpak-prototype` branch from the synced `main` of `JuergenFleiss/SlideMage-v1`. Build a locally installable x86-64 Flatpak on a KDE/Qt 6 runtime. Include SlideMage, its Python dependencies and Qt WebEngine, the LaTeX framework, and the example project used by the existing installer.

Declare the shared TeX Live extension for the chosen runtime. Use SlideMage’s `src/slidemage/assets/tex-requirements.toml` to check the available programs and packages. Set up executable and Perl library paths for LuaLaTeX, `latexmk`, `kpsewhich`, and `biber`. Open the project with the directory picker so the editor and compiler can read and write the same project tree. [Kile’s manifest](https://github.com/KDE/kile/blob/master/.flatpak-manifest.json) · [TeX Live extension setup](https://github.com/flathub/org.freedesktop.Sdk.Extension.texlive#installation)

**Acceptance checks**

- [ ] On a machine without host TeX, run SlideMage’s `--self-test --compile` from the installed Flatpak.
- [ ] Open a Beamer project containing an image and a bibliography. Edit a slide, preview it, and export the deck. Check the image and a resolved citation in the PDF.
- [ ] Verify the compiler paths resolve to the extension inside the sandbox. Restart SlideMage and reopen the saved project.

## 2. Run Claude Code in the sandbox

The Flatpak does not ship Claude Code. The Claude plugin installs the official CLI from Anthropic into the app’s data directory after the user clicks the download button. Anthropic’s updater is disabled in the sandbox; the plugin checks for updates at most daily after that consented install. Enable network access and keep Claude Code’s configuration in persistent, app-private storage. Let the CLI handle browser sign-in and the user’s choice of authentication method. SlideMage and its in-process plugins share the app’s permissions. Omit host-command permission and access to the host’s `~/.claude` directory. [Zed Terminal Threads](https://zed.dev/docs/ai/terminal-threads) · [Anthropic’s distribution conditions](https://code.claude.com/docs/en/legal-and-compliance#can-customers-offer-claude-code-in-their-products)

**Acceptance checks**

- [ ] On a machine without host Claude Code, launch the plugin-provided CLI from the installed Flatpak, complete browser sign-in, and send a prompt.
- [ ] Fully exit and restart the app. Verify Claude Code can resume using the user’s login.
- [ ] Inspect the installed Flatpak’s effective permissions, including user overrides, to confirm it has neither host-command access nor access to the host’s Claude configuration.

## 3. Translate and review a slide through the published plugin

Install Claude plugin 1.7.x (branch `feature/flatpak-claude`), use its download button to get Claude Code, and exercise its terminal, prompt insertion, MCP tools, and edit-review hooks.

**Acceptance checks**

1. Open a project through the folder picker and start Claude Code in SlideMage’s terminal.
2. Click **Translate**. Verify that the prompt appears in the terminal, is editable, and waits for the user to press Enter.
3. Submit the prompt. Verify that Claude reads the intended slide through MCP, creates the linked translation in the project, and SlideMage marks the edit for review.
4. Review the change and compile the deck. Check that the translated slide appears in the preview.
5. Stop the terminal and confirm the agent process exits. Reopen the project and verify the edit persists and Claude Code starts again with the existing login.

## Sequence and estimate

Start with the deck compile, then test browser sign-in and login persistence before integrating the plugin. Allow roughly one engineering week for the first x86-64 prototype, assuming the TeX extension covers the example deck and the official CLI works with the selected runtime.

After the end-to-end checks pass, address ARM64 and Flathub submission.

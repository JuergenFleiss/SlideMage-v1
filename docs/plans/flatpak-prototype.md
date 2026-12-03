# SlideMage Flatpak prototype

The prototype is complete when a user can open a project, compile a deck, translate a slide through the embedded Claude Code terminal, review the edit, and compile the result. TeX runs inside the Flatpak, and the Claude plugin provides Claude Code there. The user selects the project folder and decides when to submit each prompt.

## Checkpoint and handoff — 2026-12-03

The implementation is on the local `flatpak-prototype` branch. The installed x86-64 Flatpak is `io.github.SlideMage.SlideMage`, OSTree commit `4f29602b`. Use `packaging/flatpak/README.md` in the prototype checkout for build and install instructions and the acceptance commands.

- The user submitted a real Claude Pro translation through Claude plugin 1.6.0 in the installed app, using the CLI bundled at that time. The linked German slide `vsc` remains saved alongside its English source `f64`. After the portal lock fix, both review marks were restored with deck provenance for the German slide. Keep that translation for subsequent checks.
- The German preview and `../flatpak-env/demo/pdf/Risiko-messen.pdf` were verified. The exported deck contains the translated text, vector figure, and resolved Markowitz citation.
- Installed checks passed with `packaging/flatpak/check-tex.sh` and `packaging/flatpak/check-portal.sh`. The portal regression covers creation, plugin editing and preview, review persistence across reopening, and PDF output.
- The standalone bundle `../flatpak-env/SlideMage-x86_64.flatpak` (336 MB) was exported and verified offline. It imported into a scratch OSTree repo, `fsck` was clean (9206 objects), and its commit `4f29602b` equals the build repo and the installed app. The header carries the Flathub runtime repo. The user launched the installed build and confirmed it looks good.

**Decisions**

- Claude Code is no longer bundled. The `slidemage-plugin-claude` repo provides it in the Flatpak by downloading it from Anthropic into the app data dir, where it updates itself. SlideMage does not redistribute it. Check Flathub's stance on a plugin downloading a native binary before submitting.
- The Flatpak may write `~/Documents/SlideMage` (`--filesystem=xdg-documents/SlideMage:create`). The Flatpak mounts that grant at its real host path, so the app finds the folder as the one `~/*/SlideMage` mount, also when the Documents folder is localized (`Dokumente`); without one it asks Qt. Flathub wants minimal static permissions, so the Flatpak does not share `xdg-config/user-dirs.dirs`. The first start creates the example project there, so a new user starts without a dialog. **Settings → General → Projects folder → Change…** picks another folder through the portal and shows its host path (extended attribute `user.document-portal.host-path`, else the sandbox path). A chosen folder that is gone is asked for again at the next first start. Opening a project elsewhere still uses the folder picker.
- Builds for x86-64 and ARM64 run on GitHub runners after pushing to the fork `JuergenFleiss/SlideMage-v1`.
- Flathub publication is possible later. The user already maintains aTrain there.

**Next steps, in order**

1. GitHub build workflow for x86-64 and ARM64.
2. The Claude plugin installs or locates `claude`.
3. PR to `main` after user approval.

## 1. Compile a real deck

Start a `flatpak-prototype` branch from the synced `main` of `JuergenFleiss/SlideMage-v1`. Build a locally installable x86-64 Flatpak on a KDE/Qt 6 runtime. Include SlideMage, its Python dependencies and Qt WebEngine, the LaTeX framework, and the example project used by the existing installer.

Declare the shared TeX Live extension for the chosen runtime. Use SlideMage’s `src/slidemage/assets/tex-requirements.toml` to check the available programs and packages. Set up executable and Perl library paths for LuaLaTeX, `latexmk`, `kpsewhich`, and `biber`. Open the project with the directory picker so the editor and compiler can read and write the same project tree. [Kile’s manifest](https://github.com/KDE/kile/blob/master/.flatpak-manifest.json) · [TeX Live extension setup](https://github.com/flathub/org.freedesktop.Sdk.Extension.texlive#installation)

**Acceptance checks**

- [ ] On a machine without host TeX, run SlideMage’s `--self-test --compile` from the installed Flatpak.
- [ ] Open a Beamer project containing an image and a bibliography. Edit a slide, preview it, and export the deck. Check the image and a resolved citation in the PDF.
- [ ] Verify the compiler paths resolve to the extension inside the sandbox. Restart SlideMage and reopen the saved project.

## 2. Run Claude Code in the sandbox

The Flatpak does not ship Claude Code. The Claude plugin installs the official CLI from Anthropic into the app’s data directory and lets it update itself. Enable network access and keep Claude Code’s configuration in persistent, app-private storage. Let the CLI handle browser sign-in and the user’s choice of authentication method. SlideMage and its in-process plugins share the app’s permissions. Omit host-command permission and access to the host’s `~/.claude` directory. [Zed Terminal Threads](https://zed.dev/docs/ai/terminal-threads) · [Anthropic’s distribution conditions](https://code.claude.com/docs/en/legal-and-compliance#can-customers-offer-claude-code-in-their-products)

**Acceptance checks**

- [ ] On a machine without host Claude Code, launch the plugin-provided CLI from the installed Flatpak, complete browser sign-in, and send a prompt.
- [ ] Fully exit and restart the app. Verify Claude Code can resume using the user’s login.
- [ ] Inspect the installed Flatpak’s effective permissions, including user overrides, to confirm it has neither host-command access nor access to the host’s Claude configuration.

## 3. Translate and review a slide through the published plugin

Install Claude plugin v1.6.0 through SlideMage’s catalogue. Start with the released plugin and exercise its existing terminal, prompt insertion, MCP tools, and edit-review hooks. [Claude plugin v1.6.0](https://github.com/SlideMage/slidemage-plugin-claude/releases/tag/v1.6.0)

**Acceptance checks**

1. Open a project through the folder picker and start Claude Code in SlideMage’s terminal.
2. Click **Translate**. Verify that the prompt appears in the terminal, is editable, and waits for the user to press Enter.
3. Submit the prompt. Verify that Claude reads the intended slide through MCP, creates the linked translation in the project, and SlideMage marks the edit for review.
4. Review the change and compile the deck. Check that the translated slide appears in the preview.
5. Stop the terminal and confirm the agent process exits. Reopen the project and verify the edit persists and Claude Code starts again with the existing login.

## Sequence and estimate

Start with the deck compile, then test browser sign-in and login persistence before integrating the plugin. Allow roughly one engineering week for the first x86-64 prototype, assuming the TeX extension covers the example deck and the official CLI works with the selected runtime.

After the end-to-end checks pass, address ARM64 and Flathub submission.

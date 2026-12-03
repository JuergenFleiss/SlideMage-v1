# SlideMage Flatpak prototype

The prototype is complete when a user can open a project, compile a deck, translate a slide through the embedded Claude Code terminal, review the edit, and compile the result. Both TeX and Claude Code run inside the Flatpak. The user selects the project folder and decides when to submit each prompt.

## Checkpoint and handoff — 2026-12-03

The implementation is at `b51d1b1c` on the local `flatpak-prototype` branch. The installed x86-64 Flatpak is `io.github.SlideMage.SlideMage`, OSTree commit `4f29602b`. Use `packaging/flatpak/README.md` in the prototype checkout for build and install instructions and the acceptance commands.

- The user submitted a real Claude Pro translation through Claude plugin 1.6.0 in the installed app. The linked German slide `vsc` remains saved alongside its English source `f64`. After the portal lock fix, both review marks were restored with deck provenance for the German slide. Keep that translation for subsequent checks.
- The German preview and `../flatpak-env/demo/pdf/Risiko-messen.pdf` were verified. The exported deck contains the translated text, vector figure, and resolved Markowitz citation.
- Installed checks passed with `packaging/flatpak/check-tex.sh` and `packaging/flatpak/check-portal.sh`. The portal regression covers creation, plugin editing and preview, review persistence across reopening, and PDF output. The pinned native Claude Code binary also started offline from the actual portal-selected directory on `4f29602b`. The live Claude Pro session took place on the preceding build.

Work is paused here. A fresh GUI picker walkthrough and a fully user-driven rerun on the final installation are optional. If the project resumes, distribution and update policy for the optional CLI, ARM64, and Flathub are separate follow-up work. The handoff can be used without access to the user's Claude account.

## 1. Compile a real deck

Start a `flatpak-prototype` branch from the synced `main` of `JuergenFleiss/SlideMage-v1`. Build a locally installable x86-64 Flatpak on a KDE/Qt 6 runtime. Include SlideMage, its Python dependencies and Qt WebEngine, the LaTeX framework, and the example project used by the existing installer.

Declare the shared TeX Live extension for the chosen runtime. Use SlideMage’s `src/slidemage/assets/tex-requirements.toml` to check the available programs and packages. Set up executable and Perl library paths for LuaLaTeX, `latexmk`, `kpsewhich`, and `biber`. Open the project with the directory picker so the editor and compiler can read and write the same project tree. [Kile’s manifest](https://github.com/KDE/kile/blob/master/.flatpak-manifest.json) · [TeX Live extension setup](https://github.com/flathub/org.freedesktop.Sdk.Extension.texlive#installation)

**Acceptance checks**

- [ ] On a machine without host TeX, run SlideMage’s `--self-test --compile` from the installed Flatpak.
- [ ] Open a Beamer project containing an image and a bibliography. Edit a slide, preview it, and export the deck. Check the image and a resolved citation in the PDF.
- [ ] Verify the compiler paths resolve to the extension inside the sandbox. Restart SlideMage and reopen the saved project.

## 2. Run Claude Code in the sandbox

For the local prototype, put a pinned, unmodified official Claude Code binary on the sandbox’s `PATH`. Enable network access and keep Claude Code’s configuration in persistent, app-private storage. Let the CLI handle browser sign-in and the user’s choice of authentication method. SlideMage and its in-process plugins share the app’s permissions. Omit host-command permission and access to the host’s `~/.claude` directory. [Zed Terminal Threads](https://zed.dev/docs/ai/terminal-threads) · [Anthropic’s distribution conditions](https://code.claude.com/docs/en/legal-and-compliance#can-customers-offer-claude-code-in-their-products)

**Acceptance checks**

- [ ] On a machine without host Claude Code, launch the CLI from the installed Flatpak, complete browser sign-in, and send a prompt.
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

After the end-to-end checks pass, decide how to distribute and update the optional CLI, then address ARM64 and Flathub submission.

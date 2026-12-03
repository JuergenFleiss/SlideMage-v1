#!/bin/sh
# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later

set -eu
app_id=io.github.SlideMage.SlideMage
scratch=$(mktemp -d "${TMPDIR:-/tmp}/slidemage-portal.XXXXXX")
profile=$(basename "$scratch")
project_path="$scratch/Example project"
portal_path=

cleanup() {
    if [ -n "$portal_path" ]; then
        flatpak run --unshare=network --command=sh "$app_id" -ec '
            rm -rf -- "$XDG_CONFIG_HOME/$1"
        ' sh "$profile" || true
        flatpak document-unexport --doc-id "$(basename "$(dirname "$portal_path")")" || true
    fi
    rm -rf -- "$scratch"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

mkdir -- "$project_path"
portal_path=$(flatpak document-export --unique --transient --allow-read --allow-write --app="$app_id" "$project_path")

run_python() {
    flatpak run --unshare=network --command=sh "$app_id" -ec '
        export XDG_CONFIG_HOME="$XDG_CONFIG_HOME/$1/config"
        export XDG_CACHE_HOME="$XDG_CONFIG_HOME/cache"
        unset SLIDEMAGE_PROJECT SLIDEMASTER_PROJECT SLIDEMAGE_LATEX SLIDEMASTER_LATEX
        . /app/share/slidemage/texlive-env.sh
        cd /
        exec python3 - "$2"
    ' sh "$profile" "$portal_path"
}

run_python <<'PY'
import sys
from pathlib import Path

from slidemage import ai_review, app_settings, deck_scan, project, slide_versioning
from slidemage.ai.agent_toolbox import agent_toolbox
from slidemage.ai.agent_types import ToolCall
from slidemage.ai.workspace import Workspace, WorkspaceContext
from slidemage.compile_selftest import deck_text
from slidemage.fileio import atomic_write, read_text_exact, write_text_exact
from slidemage.version import VERSION_NUMBER

root = Path(sys.argv[1])
assert project.is_flatpak_document_path(root), root
assert not list(root.iterdir()), root
project.init_project(root, copy_example=True)
root = root.resolve()
assert project.is_project(root), root
assert not (root.parent / "latex").exists(), root.parent
assert project.fallback_framework_dir(root) == Path("/app/share/slidemage/latex")
for path in ("decks/slidemage-manual.tex", "media/correlation-matrix-example.png", "SlideMage.bib"):
    assert (root / path).read_bytes() == (project.template_dir("example") / path).read_bytes(), path

project.save_last_project(root)
project.record_project_open(root, VERSION_NUMBER)
slide = root / "slides/1rb-EN-Figureframe-current.tex"
original = read_text_exact(slide)
newline = "\r\n" if "\r\n" in original else "\n"
write_text_exact(slide, original + newline + "% Flatpak portal edit test" + newline, expected_text=original)
atomic_write(root / "media/portal-test.txt", "New project file\n", exclusive=True)
print("Created the example project and saved a slide edit through the portal")

ctx = project.ProjectContext.at(root)
app_settings.set(ctx, slide_versioning.RENDER_CHANGES_SETTING_KEY, True)
deck_path = ctx.decks_dir / "portal-test.tex"
body = deck_text("slidemage", "lmsans").replace(
    r"\end{document}", r"\slide{1rb-EN-Figureframe}" + "\n" + r"\end{document}"
)
atomic_write(deck_path, body, exclusive=True)
deck = next(deck for deck in deck_scan.scan_decks(ctx) if deck.path == deck_path)
workspace = Workspace(ctx, WorkspaceContext(deck=deck, slide_id="1rb", path=slide))
tools = agent_toolbox(workspace, "slide", slide)
result = tools.execute(ToolCall("portal-review", "modify_slide", {
    "slide": slide.relative_to(root).as_posix(),
    "edits": [{"old": "Figure only:", "new": "Portal review edit:"}],
}))
assert not result.is_error and result.images, result.text
assert ai_review.is_unreviewed(ctx, slide), result.text
print("Edited the slide with the plugin tool, rendered a preview, and recorded a review flag", flush=True)
PY

run_python <<'PY'
import sys
from pathlib import Path

import pymupdf

from slidemage import ai_review, deck_scan, project
from slidemage.compile_selftest import _compile
from slidemage.version import VERSION_NUMBER

root = Path(sys.argv[1]).resolve()
assert project.load_last_project() == root
assert project.recent_projects()[0] == root
assert project.discover() == root
assert project.read_project_info(root)["last_app_version"] == VERSION_NUMBER
slide = root / "slides/1rb-EN-Figureframe-current.tex"
assert slide.read_text(encoding="utf-8").endswith("\n% Flatpak portal edit test\n")
assert (root / "media/portal-test.txt").read_text(encoding="utf-8") == "New project file\n"
ctx = project.ProjectContext.at(root)
entry = ai_review.unreviewed(ctx)[slide.relative_to(root).as_posix()]
assert entry["kind"] == "edit" and entry["source"] == "modify_slide", entry
assert "Figure only:" in ai_review.last_before(ctx, slide)
ai_review.mark_reviewed(ctx, [slide])
assert not ai_review.is_unreviewed(ctx, slide)
print("Reopened the project, found the saved edit, and cleared its review flag", flush=True)

deck = next(deck for deck in deck_scan.scan_decks(ctx) if deck.name == "portal-test")
passed, detail = _compile(ctx, deck, "LMSans10-Regular", lambda _line: None)
assert passed, detail
pdf = Path(detail)
assert pdf.is_relative_to(root), pdf
with pymupdf.open(pdf) as document:
    assert any("Portal review edit" in page.get_text() for page in document), pdf
print("Compiled the edited deck with the image and resolved citation through the portal", flush=True)
PY

grep -Fq '% Flatpak portal edit test' "$project_path/slides/1rb-EN-Figureframe-current.tex"
grep -Fq 'Portal review edit' "$project_path/slides/1rb-EN-Figureframe-current.tex"

# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later
"""The example project's previews, rendered once at packaging time: a new user's `slidemage-example` starts with them.

`python -m slidemage.example_renders build <out_dir>` compiles deck slidemage-manual (Instructor view, English) in a
fresh copy of the bundled example, renders its remaining slides, and leaves the render store in <out_dir>. Packaging bundles that folder next to the
example (`project.template_dir("example-renders")`); `project.init_project` calls `seed` to copy it into the new
project's render store. The render keys name paths under the project and the home folder, not locate them
(render_evidence._named), so the renders count as current in any folder and for any user, as long as the TeX
installation is the same (the keys hold the engine's version and the tools' resolved paths and hashes). Elsewhere
they show as outdated until the normal background previews render them again (docs/plans/prerendered-example.md).
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading

from . import project

DECK, VIEW, LANGUAGE = "slidemage-manual", "instructor", "EN"
SEED = "example-renders"


def seed(project_root: Path) -> None:
    """Copy the bundled renders (if this run has them) into the render store of the new project at `project_root`,
    unless it has one."""
    source = project.template_dir(SEED)
    target = project.render_store_cache_dir(project_root)
    if source is not None and not os.path.lexists(target):
        shutil.copytree(source, target)


def build(out_dir: Path) -> int:
    """Compile the example's manual (Instructor, English), keep its slides in a new render store at `out_dir`, and
    render the rest (those the compile does not give) there, headless, one batch at a time. Returns the number of
    slides that did not render."""
    from . import background_renders, compile_records, compiler, deck_scan, render_store
    from .idle_gate import IdleGate

    from . import _seed_debug
    import logging
    logging.basicConfig(level=logging.WARNING, stream=sys.stdout)
    logging.getLogger("slidemage.background").setLevel(logging.DEBUG)
    _seed_debug.dump("build")
    with tempfile.TemporaryDirectory(prefix="slidemage-example-") as tmp:
        root = Path(tmp) / "slidemage-example"
        project.init_project(root)
        ctx = project.ProjectContext.at(root)
        deck = next(deck for deck in deck_scan.scan_decks(ctx) if deck.name == DECK)
        store = render_store.RenderStore(ctx, out_dir)
        gate = IdleGate(startup_delay=0, idle_after=0, only_on_mains=lambda: False, cpu_load=lambda: 0.0, is_busy=lambda: [])
        renderer = background_renders.BackgroundRenderer(ctx, store, gate=gate, decks=lambda: [deck])
        try:
            # The whole-deck compile the app runs for a deck: its slides go to the store (ingest_compile, as in
            # BackgroundPreviews._on_compiled), and the slides that need their deck can then be rendered in it.
            job = compiler.CompileJob(deck, VIEW, None, language=LANGUAGE)
            published = []          # run_job returns once the PDF is on its way to its place: (done, PDF)
            ready = threading.Event()
            if not compiler.run_job(ctx, job, lambda line: None, on_relocated=lambda *result: (published.append(result), ready.set())):
                raise RuntimeError(f"the example's {DECK} did not compile")
            ready.wait()
            record = compile_records.read_record(ctx.build_dir, job.jobname)
            if not published[0][0] or record is None:
                raise RuntimeError(f"the example's {DECK} was not published")
            print('SEEDDEBUG ingested', renderer.ingest_compile(job, published[0][1], record), flush=True)
            units = background_renders.deck_units(ctx, deck, VIEW, LANGUAGE, context_ready=lambda: True)
            renderer._plan = [(n, unit) for n, unit in enumerate(units) if not renderer.resolver.lookup(unit).usable]
            while renderer._plan or renderer.scheduler.pending():
                renderer._top_up()
                renderer.scheduler.run_next()
            failed = sum(not renderer.resolver.lookup(unit).usable for unit in units)
        finally:
            renderer.stop()
            store.close()
            shutil.rmtree(project.project_cache_dir(root), ignore_errors=True)
    for name in ("work", "tmp", "trash-*"):
        for path in out_dir.glob(name):
            shutil.rmtree(path)
    return failed


def main(argv=None) -> int:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    parser = argparse.ArgumentParser(prog="python -m slidemage.example_renders", description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=["build"])
    parser.add_argument("out_dir", type=Path, help="a new folder for the render store")
    args = parser.parse_args(argv)
    failed = build(args.out_dir.resolve())
    print(f"{failed} slides did not render" if failed else f"rendered into {args.out_dir}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

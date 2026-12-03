#!/bin/sh
# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later

set -eu
app_id=io.github.SlideMage.SlideMage

flatpak run --command=sh "$app_id" -ec '
    . /app/share/slidemage/texlive-env.sh
    exec python3 -
' <<'PY'
import shutil
import subprocess
from pathlib import Path

from slidemage.tex_needs import own_needs


def from_extension(value):
    return bool(value) and Path(value).resolve().is_relative_to("/app/texlive")


needs = own_needs()
programs = [item.name for item in needs.programs] + ["perl"]
failed = []
for name in programs:
    path = shutil.which(name)
    print(f"{name}: {path or 'missing'}")
    if not from_extension(path):
        failed.append(name)

if "kpsewhich" not in failed:
    for item in needs.tex:
        result = subprocess.run(["kpsewhich", item.file], text=True, capture_output=True, timeout=20)
        path = result.stdout.strip()
        print(f"{item.file}: {path or ('missing (optional)' if item.optional else 'missing')}")
        if not item.optional and (result.returncode or not from_extension(path)):
            failed.append(item.file)

if failed:
    raise SystemExit(f"TeX Live extension requirements failed: {', '.join(failed)}")
PY

flatpak run "$app_id" --self-test --compile "$@"

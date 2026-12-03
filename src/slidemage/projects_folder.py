# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Flatpak's projects folder: where the first start creates the example project, so a new user can start without
a dialog. The Flatpak may write SlideMage in the Documents folder (packaging/flatpak); Settings -> General can point the folder
elsewhere, through the folder picker (the desktop portal keeps that grant). A native install has no such folder."""
from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

from . import project

FILENAME = "projects_folder"
EXAMPLE_NAME = "slidemage-example"
HOST_PATH_XATTR = "user.document-portal.host-path"     # on a folder the document portal exports: where it really is


def in_flatpak() -> bool:
    return bool(os.environ.get("FLATPAK_ID"))


def default_folder() -> Path:
    """The Flatpak mounts its xdg-documents/SlideMage grant at the folder's real host path, whatever the Documents
    folder is called there (Dokumente), and shows no other part of the home folder: the one such mount, else Qt's guess."""
    from PySide6.QtCore import QStandardPaths

    mounted = [path for path in Path.home().glob("*/SlideMage") if os.path.ismount(path)]
    if len(mounted) == 1:
        return mounted[0]
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)) / "SlideMage"


def get() -> Path:
    """The folder chosen in Settings, else the default."""
    try:
        text = (project.config_dir() / FILENAME).read_text(encoding="utf-8").strip()
    except OSError:
        text = ""
    return Path(text) if text else default_folder()


def set(path: Path) -> None:
    file = project.config_dir() / FILENAME
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(str(path), encoding="utf-8")


def available() -> Path | None:
    """The folder if it can be used: it exists, or it is the default, which the Flatpak may create. None outside the
    Flatpak and for a chosen folder that is gone."""
    if not in_flatpak():
        return None
    folder = get()
    try:
        if folder == default_folder():
            folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    return folder if folder.is_dir() else None


def first_start_project(choose: Callable[[], Path | None]) -> Path | None:
    """The example project in the projects folder, in the Flatpak when no project was opened before. `choose` asks
    for another folder when the chosen one is gone. None: show the start screen."""
    if not in_flatpak() or project.recent_projects():
        return None
    folder = available() or choose()
    if folder is None:
        return None
    path = folder / EXAMPLE_NAME
    try:
        if not project.is_project(path):
            project.init_project(path)
    except (project.ProjectCreationError, OSError):
        return None
    return path


def host_path(path: Path) -> str:
    """The path as the user knows it. The document portal shows a chosen folder as /run/user/<uid>/doc/<id>/...,
    and tells where it is on the host in an extended attribute; without it, the path itself."""
    if project.is_flatpak_document_path(path):
        try:
            return os.fsdecode(os.getxattr(path, HOST_PATH_XATTR))
        except OSError:
            pass
    return str(path)

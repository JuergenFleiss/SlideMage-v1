# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Flatpak's projects folder: the example project on first start, a chosen folder that is gone, and the host
path the document portal reports."""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QFileDialog, QPushButton

from slidemage import project, projects_folder
from slidemage.ui.dialogs.open_project import OpenProjectSheet


@pytest.fixture(autouse=True)
def flatpak(monkeypatch, tmp_path):
    monkeypatch.setattr(project, "config_dir", lambda: tmp_path / "config")
    monkeypatch.setenv("FLATPAK_ID", "io.github.SlideMage.SlideMage")
    monkeypatch.setattr(QStandardPaths, "writableLocation", lambda location: str(tmp_path / "Dokumente"))
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")


def never() -> None:
    raise AssertionError("no folder should be asked for")


def test_the_default_folder_is_the_granted_mount_else_qts_documents_folder(tmp_path, monkeypatch):
    qt_guess = tmp_path / "Dokumente" / "SlideMage"
    assert projects_folder.default_folder() == qt_guess
    granted = tmp_path / "home" / "Dokumente" / "SlideMage"
    granted.mkdir(parents=True)
    assert projects_folder.default_folder() == qt_guess                  # a folder, but no mount
    monkeypatch.setattr(os.path, "ismount", lambda path: Path(path) == granted)
    assert projects_folder.default_folder() == granted


def test_first_start_creates_the_example_in_the_default_folder(tmp_path):
    path = projects_folder.first_start_project(never)
    assert path == tmp_path / "Dokumente" / "SlideMage" / projects_folder.EXAMPLE_NAME
    assert project.is_project(path) and (path / "decks" / "slidemage-manual.tex").is_file()
    assert not (path.parent / "latex").exists()                # the bundled framework, no copy in the user's folder


def test_only_the_first_start_creates_it(tmp_path):
    project.save_last_project(tmp_path / "elsewhere")
    assert projects_folder.first_start_project(never) is None
    assert not (tmp_path / "Dokumente").exists()


def test_a_native_install_has_no_projects_folder(monkeypatch):
    monkeypatch.delenv("FLATPAK_ID")
    assert projects_folder.first_start_project(never) is None and projects_folder.available() is None


def test_an_existing_example_is_opened_not_recreated(tmp_path):
    first = projects_folder.first_start_project(never)
    (first / "slides" / "mine.tex").write_text("kept", encoding="utf-8")
    assert projects_folder.first_start_project(never) == first
    assert (first / "slides" / "mine.tex").read_text(encoding="utf-8") == "kept"


def test_a_chosen_folder_that_is_gone_asks_for_another(tmp_path):
    projects_folder.set(tmp_path / "gone")
    assert projects_folder.available() is None
    other = tmp_path / "other"
    other.mkdir()
    path = projects_folder.first_start_project(lambda: other)
    assert path == other / projects_folder.EXAMPLE_NAME and project.is_project(path)
    assert projects_folder.first_start_project(lambda: None) is None      # cancelled: the start screen


def test_choosing_a_folder_keeps_it(tmp_path, monkeypatch, qapp):
    from slidemage.ui.dialogs.open_project import choose_projects_folder
    answers = iter([str(tmp_path), ""])
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: next(answers))
    assert choose_projects_folder() == tmp_path and projects_folder.get() == tmp_path
    assert choose_projects_folder() is None and projects_folder.get() == tmp_path


def test_host_path_is_the_portals_answer_or_the_path_itself(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    portal = runtime / "doc" / "abc" / "Lectures"
    portal.mkdir(parents=True)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(runtime))
    asked = []

    def fake_getxattr(path, name):
        asked.append((path, name))
        return b"/home/me/Lectures"

    monkeypatch.setattr(os, "getxattr", fake_getxattr, raising=False)
    assert projects_folder.host_path(portal) == "/home/me/Lectures"
    assert asked == [(portal, "user.document-portal.host-path")]
    monkeypatch.setattr(os, "getxattr", lambda *args: (_ for _ in ()).throw(OSError()), raising=False)
    assert projects_folder.host_path(portal) == str(portal)         # no attribute: the sandbox path
    assert projects_folder.host_path(tmp_path) == str(tmp_path)     # not a portal folder: never asked


def test_the_recent_list_shows_the_host_path(tmp_path, monkeypatch, qapp):
    runtime = tmp_path / "runtime"
    root = runtime / "doc" / "abc" / "Lectures"
    root.mkdir(parents=True)
    (root / project.MARKER).write_text('"id"\r\n', encoding="utf-8")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(runtime))
    monkeypatch.setattr(os, "getxattr", lambda path, name: b"/home/me/Lectures", raising=False)
    project.save_last_project(root)
    assert OpenProjectSheet(None).rows[0].sub.text() == "/home/me/Lectures"


def test_settings_show_the_host_path_and_change_the_folder(tmp_path, monkeypatch, qapp):
    from test_settings_gui import FakeApp, open_sheet
    monkeypatch.setattr(projects_folder, "host_path", lambda path: f"host:{path.name}")
    general = open_sheet(qapp, FakeApp()).general
    assert general.folder_label.text() == "host:SlideMage (not found)"
    chosen = tmp_path / "Lectures"
    chosen.mkdir()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(chosen))
    next(b for b in general.findChildren(QPushButton) if b.text() == "Change…").click()
    assert general.folder_label.text() == "host:Lectures" and projects_folder.get() == chosen

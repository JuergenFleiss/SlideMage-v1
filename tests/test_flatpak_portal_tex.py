# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from slidemage import compiler, project


@pytest.mark.skipif(sys.platform != "linux" or not shutil.which("cc"), reason="Linux C cwd recovery")
def test_portal_cwd_recovery_has_getcwd_buffer_semantics(tmp_path):
    runtime = tmp_path / "runtime"
    cwd = runtime / "doc" / "grant" / "project" / "decks"
    cwd.mkdir(parents=True)
    source = Path(__file__).resolve().parents[1] / "packaging" / "flatpak" / "portal-cwd.c"
    recovery = tmp_path / "recovery.so"
    failed = tmp_path / "failed.so"
    broken = tmp_path / "failed.c"
    broken.write_text('''
        #include <errno.h>
        #include <stddef.h>
        char *getcwd(char *buf, size_t size) {
            (void) buf;
            (void) size;
            errno = ENOENT;
            return NULL;
        }
    ''')
    for input_file, library in ((source, recovery), (broken, failed)):
        subprocess.run(["cc", "-shared", "-fPIC", "-o", str(library), str(input_file), "-ldl"],
                       check=True, timeout=15)

    probe = tmp_path / "probe.c"
    executable = tmp_path / "probe"
    probe.write_text('''
        #include <assert.h>
        #include <errno.h>
        #include <limits.h>
        #include <stdlib.h>
        #include <string.h>
        #include <sys/stat.h>
        #include <unistd.h>

        int main(int argc, char **argv) {
            char buffer[PATH_MAX];
            if (argc == 1) {
                assert(getcwd(buffer, sizeof(buffer)) == NULL && errno == ENOENT);
                return 0;
            }
            assert(getcwd(buffer, sizeof(buffer)) == buffer && strcmp(buffer, argv[1]) == 0);
            assert(getcwd(buffer, 1) == NULL && errno == ERANGE);
            assert(getcwd(NULL, 1) == NULL && errno == ERANGE);
            char *allocated = getcwd(NULL, 0);
            assert(allocated && strcmp(allocated, argv[1]) == 0);
            free(allocated);
            allocated = getcwd(NULL, PATH_MAX);
            assert(allocated && strcmp(allocated, argv[1]) == 0);
            free(allocated);

            /* A newly-created path with the same name is a different cwd. */
            assert(rmdir(argv[1]) == 0 && mkdir(argv[1], 0700) == 0);
            assert(getcwd(buffer, sizeof(buffer)) == NULL && errno == ENOENT);
            return 0;
        }
    ''')
    subprocess.run(["cc", "-o", str(executable), str(probe)], check=True, timeout=15)
    env = {**os.environ, "XDG_RUNTIME_DIR": str(runtime), "LD_PRELOAD": f"{recovery} {failed}"}
    subprocess.run([str(executable), str(cwd)], cwd=cwd, env=env, check=True, timeout=10)
    subprocess.run([str(executable)], cwd=tmp_path, env=env, check=True, timeout=10)


def test_portal_preload_is_only_in_tex_child_environment(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    portal = runtime / "doc" / "grant" / "project"
    portal.mkdir(parents=True)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(runtime))
    monkeypatch.setenv("FLATPAK_ID", "io.github.SlideMage.SlideMage")
    monkeypatch.setenv("SLIDEMAGE_PORTAL_CWD_LIBRARY", "/app/lib/libslidemage-portal-cwd.so")
    monkeypatch.setenv("LD_PRELOAD", "existing.so")

    env = compiler.build_env(project.ProjectContext.at(portal))
    assert env["LD_PRELOAD"] == "/app/lib/libslidemage-portal-cwd.so existing.so"
    assert "SLIDEMAGE_PORTAL_CWD_LIBRARY" not in env
    outside = compiler.build_env(project.ProjectContext.at(tmp_path))
    assert outside["LD_PRELOAD"] == os.environ["LD_PRELOAD"] == "existing.so"

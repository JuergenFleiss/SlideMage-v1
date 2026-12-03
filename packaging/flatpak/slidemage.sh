#!/bin/sh
# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later

set -e
. /app/share/slidemage/texlive-env.sh
export CLAUDE_CONFIG_DIR="${XDG_CONFIG_HOME}/claude"
exec python3 -m slidemage "$@"

# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later

# Sourced by the launcher. The extension's own enable.sh assumes an SDK path.
texlive=/app/texlive
if [ -d "$texlive/bin" ]; then
    texlive_arch="$(uname -m)-linux"
    export PATH="$texlive/bin/$texlive_arch:$texlive/bin:$PATH"
    export TEXMFVAR="$XDG_CACHE_HOME/texlive"
    export TEXMFCONFIG="$XDG_CONFIG_HOME/texlive"

    # Biber uses the extension's Perl and CPAN modules. The Perl release can
    # change when the shared extension is updated independently of SlideMage.
    for perl_core in "$texlive"/lib/perl5/*/"$texlive_arch"/CORE; do
        [ -f "$perl_core/libperl.so" ] || continue
        perl_dir="${perl_core%/*/*}"
        perl_version="${perl_dir##*/}"
        export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:+$LD_LIBRARY_PATH:}$texlive/lib:$perl_core"
        export PERL5LIB="$perl_dir:$texlive/lib/perl5/site_perl/$perl_version"
        break
    done
    unset texlive_arch perl_core perl_dir perl_version
fi
unset texlive

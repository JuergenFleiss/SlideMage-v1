"""TEMPORARY: print the render-key inputs (removed before the final push)."""
import hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path


def sha(p):
    try:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]
    except OSError as e:
        return str(e)


def dump(tag):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from . import background_renders, deck_scan, project, render_evidence, render_key, render_store
    from .idle_gate import IdleGate
    out = {"tag": tag}
    out["env"] = {k: v for k, v in sorted(os.environ.items()) if re.match(r"TEX|LUA|FONTCONFIG|SLIDEMAGE|XDG|HOME|PATH|LD_|PERL|FLATPAK|LANG|LC_|SOURCE_DATE|TZ", k)}
    root = Path(tempfile.mkdtemp()) / "slidemage-example"
    project.init_project(root)
    ctx = project.ProjectContext.at(root)
    v = render_evidence.ValidationPass()
    out["configuration"] = v.configuration(ctx.root, v.build_env(ctx))
    out["configuration_digest"] = render_evidence.digest(out["configuration"])
    for base in ("/usr/lib/sdk/texlive", "/app/texlive"):
        m = Path(base) / "manifest.json"
        if m.is_file():
            out["manifest_" + base] = {"sha": sha(m), "size": m.stat().st_size, "head": m.read_text()[:400]}
            out["ls_" + base] = sorted(os.listdir(base))
    for f in ("/usr/lib/sdk/texlive/enable.sh", "/app/texlive/enable.sh"):
        if os.path.isfile(f):
            out["sha_" + f] = sha(f)
    cap = []
    orig = render_key._json_hash
    render_key._json_hash = lambda d: (cap.append(d), orig(d))[1]
    deck = next(d for d in deck_scan.scan_decks(ctx) if d.name == "slidemage-manual")
    store = render_store.RenderStore(ctx, Path(tempfile.mkdtemp()) / "rs")
    gate = IdleGate(startup_delay=0, idle_after=0, only_on_mains=lambda: False, cpu_load=lambda: 0.0, is_busy=lambda: [])
    r = background_renders.BackgroundRenderer(ctx, store, gate=gate, decks=lambda: [deck])
    units = background_renders.deck_units(ctx, deck, "instructor", "EN", context_ready=lambda: True)
    out["n_units"] = len(units)
    out["engine"] = r.resolver.engine_fp
    for label, u in (("plain", next(u for u in units if not u.context)), ("context", next((u for u in units if u.context), None))):
        if u is None:
            continue
        cap.clear()
        k = r.resolver.fast_key(u)
        d = dict(cap[-1])
        d["configuration"] = render_evidence.digest(d["configuration"])
        d["languages"] = hashlib.sha256(json.dumps(d["languages"], sort_keys=True, default=str).encode()).hexdigest()[:16]
        d["context"] = str(d.get("context"))[:300]
        out["key_" + label] = {"unit": u.label, "key": k, "inputs": d}
    r.stop(); store.close()
    print("SEEDDEBUG " + json.dumps(out, sort_keys=True, default=str), flush=True)

# -*- coding: utf-8 -*-
"""Put a pack, at the tag .jig/config.toml pins, first on sys.path (the kit's copy: jig sync keeps it current).

    sys.path.insert(0, os.path.join(REPO, ".jig"))
    import use_pack
    use_pack.use("solidcraft")
    from solidcraft_pack import cli

A product pins its packs under [packs] in .jig/config.toml (`solidcraft = "v0.3.0"`). jig checks each pin out once,
read-only, into ${JIG_APPS:-~/apps}/packs/<name>/<tag>/ (`jig --project pack-facility packs fetch`); CI does the same with
.jig/fetch_packs.sh. pack-<name>'s code is the package <name>_pack in its python/ folder. A generator always runs the
pinned version: a pack that is not fetched, or another copy of it imported first, stops it with what to do.

    python3 .jig/use_pack.py --path NAME    the pinned pack's folder (CI runs its bin/ from there)
"""
import os
import sys
import tomllib

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pins():
    with open(os.path.join(REPO, ".jig", "config.toml"), "rb") as fh:
        return tomllib.load(fh).get("packs") or {}


def module(name):
    return name.replace("-", "_") + "_pack"


def where(name, tag):
    apps = os.environ.get("JIG_APPS") or os.path.expanduser("~/apps")
    return os.path.join(apps, "packs", name, tag)


def use(name):
    """Put pack-<name>'s pinned python/ first on sys.path and return its tag; stop with the fetch command if it is not
    here, or if another copy of the pack was imported first."""
    tag = pins().get(name)
    if not tag:
        raise SystemExit("use_pack: .jig/config.toml pins no pack-%s ([packs] %s = \"vX.Y.Z\")" % (name, name))
    mod, path = module(name), os.path.join(where(name, tag), "python")
    if not os.path.isfile(os.path.join(path, mod, "__init__.py")):
        raise SystemExit("use_pack: pack-%s %s is not fetched at %s: run `jig --project pack-facility packs fetch`, "
                         "or `bash .jig/fetch_packs.sh`" % (name, tag, os.path.dirname(path)))
    if path in sys.path:
        sys.path.remove(path)
    sys.path.insert(0, path)
    for m in [m for m in sys.modules if m == mod or m.startswith(mod + ".")]:
        if not os.path.abspath(getattr(sys.modules[m], "__file__", "") or "").startswith(path + os.sep):
            raise SystemExit("use_pack: another pack-%s (%s) was imported before the pinned %s"
                             % (name, sys.modules[m].__file__, tag))
    return tag


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--path":
        raise SystemExit("usage: use_pack.py --path NAME")
    _tag = pins().get(sys.argv[2])
    if not _tag:
        raise SystemExit("use_pack: .jig/config.toml pins no pack-%s" % sys.argv[2])
    print(where(sys.argv[2], _tag))

#!/usr/bin/env bash
# Check out every pack .jig/config.toml pins, at its tag, read-only, into ${JIG_APPS:-~/apps}/packs/<name>/<tag>/,
# where .jig/use_pack.py finds it: what `jig packs fetch` does on hal, for CI and for a checkout with no jig (the kit's
# copy: jig sync keeps it current). Packs are public, so no token is needed. A tag already fetched with a verified
# .jig-pack is left as it is; a project that pins none has nothing to do.
set -euo pipefail
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
exec python3 - "$repo" <<'PY'
import contextlib
import fcntl
import json
import math
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import tomllib

MARK = ".jig-pack"
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\Z")
PACK_TAG = re.compile(r"^v[0-9]+\.[0-9]+\.[0-9]+\Z")
OWNER = re.compile(r"^[A-Za-z0-9](?:-?[A-Za-z0-9])*\Z")
HEX40 = re.compile(r"^[0-9a-f]{40}\Z")
KIT_KEYS = ("organization", "hosted_allowance", "restricted")


class FetchError(Exception):
    pass


class GitTimeoutError(FetchError):
    pass


def die(msg):
    print("fetch_packs: %s" % msg, file=sys.stderr)
    sys.exit(1)


def is_regular_file(path):
    try:
        return stat.S_ISREG(os.lstat(path).st_mode)
    except OSError:
        return False


def apps_root():
    return os.path.join(os.environ.get("JIG_APPS") or os.path.expanduser("~/apps"), "packs")


def pack_paths(name, version):
    r = apps_root()
    p = os.path.join(r, name)
    return r, p, os.path.join(p, version)


def linked_path(name, version):
    for p in pack_paths(name, version):
        if os.path.islink(p):
            return p
    return None


def instance_restricted():
    cfg_home = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    kit_path = os.path.join(cfg_home, "jig", "kit.toml")
    if not os.path.lexists(kit_path):
        return False
    if not is_regular_file(kit_path):
        return False
    try:
        with open(kit_path, "rb") as f:
            kit = tomllib.load(f)
    except (OSError, ValueError):
        return False
    if not isinstance(kit, dict) or any(k not in KIT_KEYS for k in kit):
        return False
    org = kit.get("organization")
    if org is not None and (not isinstance(org, str) or len(org) > 39 or not OWNER.fullmatch(org)):
        return False
    allow = kit.get("hosted_allowance")
    if allow is not None and (isinstance(allow, bool) or not isinstance(allow, int) or allow < 1):
        return False
    restricted = kit.get("restricted")
    if restricted is not None and not isinstance(restricted, bool):
        return False
    return restricted is True


def restricted_pack(name, version):
    if linked_path(name, version) is not None:
        return True
    toml_path = os.path.join(apps_root(), name, version, "pack.toml")
    if not is_regular_file(toml_path):
        return True
    try:
        with open(toml_path, "rb") as f:
            meta = tomllib.load(f).get("pack", {})
        return not isinstance(meta, dict) or meta.get("restricted") is True
    except (OSError, ValueError, RecursionError):
        return True


def read_mark(dest):
    mark_path = os.path.join(dest, MARK)
    if not is_regular_file(mark_path):
        return None
    try:
        with open(mark_path, encoding="utf-8") as f:
            mark = json.load(f)
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(mark, dict):
        return None
    name, ver, repo, commit = mark.get("name"), mark.get("version"), mark.get("repo"), mark.get("commit")
    if not (isinstance(name, str) and name and isinstance(ver, str) and ver
            and isinstance(repo, str) and repo.strip()
            and isinstance(commit, str) and HEX40.fullmatch(commit) is not None):
        return None
    return mark


def check_dest(name, version, repo, expected_commit=None):
    bad = linked_path(name, version)
    if bad is not None:
        raise FetchError("%s %s: %s is a symlink" % (name, version, bad))
    dest = os.path.join(apps_root(), name, version)
    if not os.path.lexists(dest):
        return "absent"
    if not os.path.isdir(dest):
        raise FetchError("%s %s: %s exists and is not a directory" % (name, version, dest))
    mark_path = os.path.join(dest, MARK)
    if not os.path.lexists(mark_path):
        return "incomplete"
    mark = read_mark(dest)
    if mark is None:
        raise FetchError("%s %s: unreadable or corrupt %s at %s" % (name, version, MARK, dest))
    if mark["name"] != name or mark["version"] != version or mark["repo"] != repo:
        raise FetchError("%s %s: conflicting %s at %s" % (name, version, MARK, dest))
    if expected_commit is not None and mark["commit"] != expected_commit:
        raise FetchError("%s %s: %s commit %s disagrees with tag %s (%s)"
                         % (name, version, MARK, mark["commit"], version, expected_commit))
    if restricted_pack(name, version) and not instance_restricted():
        raise FetchError("%s %s: a restricted pack, and this instance is not restricted "
                         "(kit.toml restricted = true)" % (name, version))
    return "verified"


@contextlib.contextmanager
def pin_lock(name, version):
    bad = linked_path(name, version)
    if bad is not None:
        raise FetchError("%s %s: %s is a symlink" % (name, version, bad))
    pack_dir = os.path.join(apps_root(), name)
    os.makedirs(pack_dir, exist_ok=True)
    bad = linked_path(name, version)
    if bad is not None:
        raise FetchError("%s %s: %s is a symlink" % (name, version, bad))
    lock_path = os.path.join(pack_dir, ".%s.lock" % version)
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    while True:
        if os.path.islink(lock_path):
            raise FetchError("%s %s: lock %s is a symlink" % (name, version, lock_path))
        fd = os.open(lock_path, flags, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                st_path = os.lstat(lock_path)
            except FileNotFoundError:
                os.close(fd)
                continue
            if not stat.S_ISREG(st_path.st_mode):
                raise FetchError("%s %s: lock %s is not a regular file" % (name, version, lock_path))
            st_fd = os.fstat(fd)
            if st_path.st_dev == st_fd.st_dev and st_path.st_ino == st_fd.st_ino:
                break
        except BaseException:
            os.close(fd)
            raise
        os.close(fd)
    try:
        yield
    finally:
        try:
            os.unlink(lock_path)
        except OSError:
            pass
        os.close(fd)


def reap_pg(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        try:
            os.killpg(proc.pid, 0)
        except (ProcessLookupError, PermissionError):
            break
        time.sleep(0.01)
    for pipe in (proc.stdout, proc.stderr):
        if pipe is not None:
            pipe.close()


def ignore_signal(signum, frame):
    pass


def die_of(signum):
    """Leave on a signal by an exception, so the `except BaseException` and `finally` blocks on the way out reap git
    and clear staging and the lock. From here on SIGTERM and SIGHUP do nothing: a second one must not cut that short."""
    if signum == signal.SIGINT:
        raise KeyboardInterrupt
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, ignore_signal)
    raise SystemExit(128 + signum)


def die_on_signal(signum, frame):
    die_of(signum)


def hold_signals(held):
    """Hold SIGINT, SIGTERM and SIGHUP back (main thread only) until the caller owns git's handle. One that is
    ignored stays ignored."""
    old = {}
    try:
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            now = signal.getsignal(sig)
            if now is None or now == signal.SIG_IGN or now is ignore_signal:
                continue
            old[sig] = signal.signal(sig, lambda signum, frame: held.append(signum))
    except ValueError:                  # not the main thread: no handler of ours to defer
        pass
    return old


def release_signals(old):
    for sig, handler in old.items():
        signal.signal(sig, handler)


def git(*args, cwd=None, timeout=None):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    held = []
    old = hold_signals(held)
    try:
        proc = subprocess.Popen(["git"] + list(args), cwd=cwd, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                env=env, start_new_session=True)
    except BaseException:
        release_signals(old)
        if held:                  # git never started: the signal held meanwhile still ends the fetch
            die_of(held[0])
        raise
    try:
        release_signals(old)      # a signal now raises inside this try, which reaps the group
        if held:
            die_of(held[0])
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        reap_pg(proc)
        raise GitTimeoutError("git %s timed out after %ss" % (args[0], timeout))
    except BaseException:
        reap_pg(proc)
        raise
    if proc.returncode != 0:
        raise FetchError("git %s: %s" % (args[0], (err or out).strip()[-500:]))
    return out.strip()


def files_read_only(top):
    for d, dirs, files in os.walk(top):
        for fn in files:
            p = os.path.join(d, fn)
            if not os.path.islink(p):
                os.chmod(p, os.stat(p).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def writable(top):
    if os.path.islink(top) or not os.path.exists(top):
        return
    os.chmod(top, os.stat(top).st_mode | stat.S_IRWXU)
    for d, dirs, files in os.walk(top):
        for sub in dirs:
            p = os.path.join(d, sub)
            if not os.path.islink(p):
                os.chmod(p, os.stat(p).st_mode | stat.S_IRWXU)


def fetch_one(owner, name, version, clone_timeout):
    repo = "%s/pack-%s" % (owner, name)
    dest = os.path.join(apps_root(), name, version)
    if check_dest(name, version, repo) == "verified":
        return dest
    with pin_lock(name, version):
        if check_dest(name, version, repo) == "verified":
            return dest
        pack_dir = os.path.dirname(dest)
        tmp = tempfile.mkdtemp(prefix=".%s.tmp-%d-" % (version, os.getpid()), dir=pack_dir)
        try:
            os.chmod(tmp, 0o755)
            try:
                git("clone", "-q", "--depth", "1", "--branch", version, "-c", "advice.detachedHead=false",
                    "https://github.com/%s.git" % repo, tmp, timeout=clone_timeout)
            except GitTimeoutError as e:
                raise FetchError("%s %s: %s" % (name, version, e))
            try:
                git("show-ref", "--verify", "-q", "refs/tags/" + version, cwd=tmp)
            except FetchError:
                raise FetchError("%s: %s is not a tag of %s" % (name, version, repo))
            commit = git("rev-parse", "HEAD", cwd=tmp)
            if commit != git("rev-parse", version + "^{commit}", cwd=tmp):
                raise FetchError("%s: the checkout is not at the tag %s" % (name, version))
            toml_path = os.path.join(tmp, "pack.toml")
            try:
                if not is_regular_file(toml_path):
                    raise ValueError("missing or not a regular file")
                with open(toml_path, "rb") as f:
                    meta = tomllib.load(f).get("pack", {})
                if not isinstance(meta, dict):
                    raise ValueError("[pack] is not a table")
                said = meta.get("name")
            except (OSError, ValueError, RecursionError) as e:
                raise FetchError("%s %s: no readable pack.toml (%s)" % (name, version, e))
            if said != name:
                raise FetchError("%s %s: its pack.toml names %r" % (name, version, said))
            if meta.get("restricted") is True and not instance_restricted():
                raise FetchError("%s %s: a restricted pack, and this instance is not restricted "
                                 "(kit.toml restricted = true)" % (name, version))
            git_dir = os.path.join(tmp, ".git")
            if os.path.islink(git_dir):
                os.unlink(git_dir)
            else:
                shutil.rmtree(git_dir)
            tmp_mark = os.path.join(tmp, MARK)
            if os.path.lexists(tmp_mark):
                raise FetchError("%s %s: repository already contains %s" % (name, version, MARK))
            with open(tmp_mark, "w", encoding="utf-8") as f:
                json.dump({"name": name, "version": version, "repo": repo, "commit": commit}, f, indent=2)
                f.write("\n")
            files_read_only(tmp)     # files only: a CI job's temp folder must stay deletable
            state = check_dest(name, version, repo, expected_commit=commit)
            if state == "verified":
                return dest
            if state == "incomplete":
                writable(dest)
                shutil.rmtree(dest)
            os.rename(tmp, dest)
        finally:
            if os.path.exists(tmp):
                writable(tmp)
                shutil.rmtree(tmp, ignore_errors=True)
    return dest


def main(repo_dir):
    cfg_path = os.path.join(repo_dir, ".jig", "config.toml")
    try:
        with open(cfg_path, "rb") as f:
            cfg = tomllib.load(f)
    except (OSError, ValueError) as e:
        die("%s: %s" % (cfg_path, e))
    raw_packs = cfg.get("packs")
    if raw_packs is None:
        raw_packs = {}
    if not isinstance(raw_packs, dict):
        die("packs must be a table in %s" % cfg_path)
    for k, v in raw_packs.items():
        if not (isinstance(k, str) and ID.fullmatch(k) and isinstance(v, str) and PACK_TAG.fullmatch(v)):
            die("packs.%s = %r in %s: expected a pack id and a tag like \"v1.2.3\"" % (k, v, cfg_path))
    if not raw_packs:
        print("fetch_packs: .jig/config.toml pins no pack")
        return 0
    try:
        clone_timeout = float(os.environ.get("FETCH_PACKS_TIMEOUT") or "120")
    except ValueError:
        die("FETCH_PACKS_TIMEOUT must be a positive number")
    if not math.isfinite(clone_timeout) or not 0 < clone_timeout <= 86400:
        die("FETCH_PACKS_TIMEOUT must be a positive number of seconds, at most 86400")
    owner = os.environ.get("PACK_OWNER") or ""
    if not owner:
        proj = cfg.get("project")
        if proj is not None and not isinstance(proj, dict):
            die("project must be a table in %s" % cfg_path)
        if isinstance(proj, dict) and "repo" in proj:
            prepo = proj["repo"]
            if not isinstance(prepo, str) or "/" not in prepo:
                die("project.repo must be <owner>/<repo> in %s" % cfg_path)
            owner = prepo.split("/", 1)[0]
    if not owner:
        owner = "MDGammage"
    if len(owner) > 39 or not OWNER.fullmatch(owner):
        die("invalid GitHub owner %r" % owner)
    failed = []
    for name, tag in sorted(raw_packs.items()):
        try:
            dest = fetch_one(owner, name, tag, clone_timeout)
            print("pack-%s %s: %s" % (name, tag, dest))
        except (FetchError, OSError) as e:
            failed.append(name)
            print("fetch_packs: %s" % e, file=sys.stderr)
    return 1 if failed else 0


for sig in (signal.SIGTERM, signal.SIGHUP):     # a signalled run must not leave a clone or a staging folder
    if signal.getsignal(sig) != signal.SIG_IGN:     # one the caller ignores (nohup) stays ignored
        signal.signal(sig, die_on_signal)
sys.exit(main(sys.argv[1]))
PY

#!/usr/bin/env python3
"""Auto-deploy the showcase snapshot (docs/data.json) to GitHub Pages.

Called by monitor.py after every polling cycle (maybe_deploy), or manually:
  python3 deploy_showcase.py --force      # export + commit + push now (ignores trigger rules)
  python3 deploy_showcase.py              # apply the normal trigger rules once
  python3 deploy_showcase.py --dry-run    # export & compare only, never commit/push

Trigger: this cycle found new items (new > 0), OR the last successful deploy is
older than DEPLOY_MAX_AGE_SEC (6h, refreshes health / poll time), OR local
commits are still unpushed. docs/data.json is only committed when its content
really changed compared with HEAD (pure timestamp fields generated_at /
overview.last_poll_at are ignored) -- except when new > 0, which always pushes.
Only docs/data.json and docs/sitemap.xml are ever committed. Every git network call has a timeout.
Never raises out of maybe_deploy(): failures are logged and recorded in
data/deploy_status.json (surfaced in status.json and check.py --health).
"""
import argparse, datetime as dt, fcntl, json, logging, os, subprocess, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_REL = "docs/data.json"
DATA_FILE = os.path.join(BASE, DATA_REL)
SITEMAP_REL = "docs/sitemap.xml"  # written by export_showcase.py; committed together with data.json
STATE_FILE = os.path.join(BASE, "data", "deploy_status.json")
LOCK_FILE = os.path.join(BASE, "data", "deploy.lock")
BRANCH = "main"
DEPLOY_MAX_AGE_SEC = int(os.environ.get("SHOWCASE_DEPLOY_MAX_AGE_SEC", 6 * 3600))
NET_TIMEOUT = 90      # seconds per push/pull/fetch
LOCAL_TIMEOUT = 30    # seconds per local git command
EXPORT_TIMEOUT = 120

log = logging.getLogger("monitor")


def _iso(t=None):
    return (t or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(s):
    try:
        return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def read_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _write_state(st):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1, ensure_ascii=False)
    os.replace(tmp, STATE_FILE)


class GitError(RuntimeError):
    pass


def git(*args, timeout=LOCAL_TIMEOUT, check=True):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true",
               GIT_SSH_COMMAND="ssh -oBatchMode=yes")
    try:
        p = subprocess.run(["git", *args], cwd=BASE, capture_output=True, text=True,
                           timeout=timeout, env=env, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise GitError(f"git {' '.join(args)} timed out after {timeout}s")
    if check and p.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed ({p.returncode}): {(p.stderr or p.stdout).strip()[:400]}")
    return p


def _normalize(obj):
    """Drop pure timestamp fields so unchanged content is detected as unchanged."""
    if not isinstance(obj, dict):
        return obj
    o = json.loads(json.dumps(obj))
    o.pop("generated_at", None)
    if isinstance(o.get("overview"), dict):
        o["overview"].pop("last_poll_at", None)
    return o


def _content_changed(new_text, old_text):
    try:
        return _normalize(json.loads(new_text)) != _normalize(json.loads(old_text))
    except Exception:
        return new_text != old_text


def _ahead_behind():
    p = git("rev-list", "--left-right", "--count", f"HEAD...origin/{BRANCH}", check=False)
    try:
        a, b = p.stdout.split()
        return int(a), int(b)
    except Exception:
        return 0, 0


def _push_with_retry():
    p = git("push", "origin", f"HEAD:{BRANCH}", timeout=NET_TIMEOUT, check=False)
    if p.returncode == 0:
        return
    log.warning("showcase push rejected/failed, trying pull --rebase then retry: %s", (p.stderr or p.stdout).strip()[:300])
    r = git("pull", "--rebase", "--autostash", "origin", BRANCH, timeout=NET_TIMEOUT, check=False)
    if r.returncode != 0:
        git("rebase", "--abort", check=False)
        raise GitError(f"push failed and pull --rebase failed: {(r.stderr or r.stdout).strip()[:300]}")
    p = git("push", "origin", f"HEAD:{BRANCH}", timeout=NET_TIMEOUT, check=False)
    if p.returncode != 0:
        raise GitError(f"push failed after rebase retry: {(p.stderr or p.stdout).strip()[:300]}")


def _deploy(new_items, force, dry_run, reason):
    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch != BRANCH:
        return "skipped", f"not on {BRANCH} (on {branch})", None
    if os.path.exists(os.path.join(BASE, ".git", "rebase-merge")) or os.path.exists(os.path.join(BASE, ".git", "rebase-apply")):
        return "skipped", "repository is in the middle of a rebase", None
    staged = git("diff", "--cached", "--name-only").stdout.split()
    if staged:
        return "skipped", f"index has staged changes ({', '.join(staged[:5])}); not touching it", None

    # export into memory first; write only if we decide to keep it
    old_text = open(DATA_FILE, encoding="utf-8").read() if os.path.exists(DATA_FILE) else ""
    p = subprocess.run([sys.executable, os.path.join(BASE, "export_showcase.py")], cwd=BASE,
                       capture_output=True, text=True, timeout=EXPORT_TIMEOUT)
    if p.returncode != 0:
        raise RuntimeError(f"export_showcase.py failed: {(p.stderr or p.stdout).strip()[:300]}")
    new_text = open(DATA_FILE, encoding="utf-8").read()
    head = git("show", f"HEAD:{DATA_REL}", check=False)
    head_text = head.stdout if head.returncode == 0 else ""
    changed = _content_changed(new_text, head_text)
    must_commit = changed or ((new_items > 0 or force) and new_text != head_text)
    gen = None
    try:
        gen = json.loads(new_text).get("generated_at")
    except Exception:
        pass

    if dry_run:
        if new_text != old_text:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                f.write(old_text)
        return "dry-run", f"changed={changed} must_commit={bool(must_commit)} generated_at={gen}", None

    if not must_commit:
        # keep repo clean: data.json is generated, so restore the committed version
        if head.returncode == 0:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                f.write(head_text)
        git("checkout", "--", SITEMAP_REL, check=False)
        ahead, _ = _ahead_behind()
        if ahead:
            _push_with_retry()
            return "pushed", f"content unchanged; pushed {ahead} pending commit(s)", git("rev-parse", "--short", "HEAD").stdout.strip()
        return "unchanged", f"docs/data.json content unchanged (reason: {reason})", git("rev-parse", "--short", "HEAD").stdout.strip()

    git("add", "--", DATA_REL, SITEMAP_REL)
    msg = f"showcase: refresh data.json ({reason})"
    git("commit", "--only", "-m", msg, "--", DATA_REL, SITEMAP_REL)
    sha = git("rev-parse", "--short", "HEAD").stdout.strip()
    _push_with_retry()
    return "pushed", f"committed and pushed {sha} ({reason})", sha


def maybe_deploy(new_items=0, force=False, dry_run=False, cycle_ok=True):
    """Entry point for monitor.py. Never raises. Returns result string."""
    st = read_state()
    now = dt.datetime.now(dt.timezone.utc)
    try:
        os.makedirs(os.path.dirname(LOCK_FILE), exist_ok=True)
        lockf = open(LOCK_FILE, "w")
        try:
            fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log.info("showcase deploy: another deploy is running, skip")
            return "busy"
        try:
            reason = None
            if force:
                reason = "manual"
            elif new_items and new_items > 0:
                reason = f"{new_items} new item(s)"
            else:
                last = _parse(st.get("last_success_at"))
                if last is None or (now - last).total_seconds() >= DEPLOY_MAX_AGE_SEC:
                    reason = "periodic refresh"
                else:
                    try:
                        ahead, _ = _ahead_behind()
                    except Exception:
                        ahead = 0
                    if ahead:
                        reason = "unpushed commits"
            if reason is None:
                return "not-due"
            t0 = time.monotonic()
            result, detail, sha = _deploy(new_items or 0, force, dry_run, reason)
            st.update(last_attempt_at=_iso(now), last_result=result, last_detail=detail, last_reason=reason)
            if result in ("pushed", "unchanged"):
                st["last_success_at"] = _iso(now)
                st["consecutive_failures"] = 0
                st["last_error"] = None
            if result == "pushed":
                st["last_push_at"] = _iso(now)
                st["last_commit"] = sha
            if result == "unchanged":
                st["last_commit"] = sha
            log.info("showcase deploy: %s - %s (%.1fs)", result, detail, time.monotonic() - t0)
            return result
        finally:
            fcntl.flock(lockf, fcntl.LOCK_UN)
            lockf.close()
    except Exception as e:
        err = f"{type(e).__name__}: {e}"[:500]
        st.update(last_attempt_at=_iso(now), last_result="failed", last_error=err, last_detail=None,
                  consecutive_failures=int(st.get("consecutive_failures") or 0) + 1)
        log.error("showcase deploy failed (monitor keeps running): %s", err)
        return "failed"
    finally:
        try:
            if not dry_run:
                _write_state(st)
        except Exception:
            log.exception("could not write deploy state")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--new", type=int, default=0)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    r = maybe_deploy(new_items=a.new, force=a.force, dry_run=a.dry_run)
    print(json.dumps(dict(result=r, **read_state()), ensure_ascii=False, indent=1))
    return 0 if r not in ("failed",) else 1


if __name__ == "__main__":
    sys.exit(main())

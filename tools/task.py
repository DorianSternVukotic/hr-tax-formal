"""Ploča zadataka u gitu: preuzmite zadatak prije početka i šaljite napredak u hodu.

Jedna datoteka po zadatku, tasks/<ID>.md. Svaka naredba najprije povuče promjene i odmah pošalje svoje, pa je udaljeni
repozitorij jedini izvor istine, a preuzimanje svi vide za nekoliko sekundi. Kad dvoje preuzima isti zadatak, mijenjaju
iste retke zaglavlja, pa se drugi push odbija i njegov rebase javlja sukob: taj čisto gubi i dozna tko je bio brži.

    python -I -X utf8 tools/task.py list [--all]          otvoreni i preuzeti zadaci (najprije povuče promjene)
    python -I -X utf8 tools/task.py show ID
    python -I -X utf8 tools/task.py new ID [ID ...] --title T [--body B] [--depends X,Y] [--claim] [--add PATH ...]
    python -I -X utf8 tools/task.py claim ID [--takeover] [--hours 12]
    python -I -X utf8 tools/task.py beat ID "napredak" [--add PATH ...] [--hours 12]
    python -I -X utf8 tools/task.py done ID "rezultat" [--add PATH ...] [--tokens N]
    python -I -X utf8 tools/task.py release ID "zašto"
    python -I -X utf8 tools/task.py block ID "što je potrebno"
    python -I -X utf8 tools/task.py note ID "tekst"       bilo tko: pitanje ili napomena uz bilo koji zadatak

Tko ste: --as VLASNIK ili `git config task.owner "<osoba>/<agent>"` (npr. alice/claude-code, bob/codex).
--add PATH te datoteke (rezultate, djelomične izlaze) sprema i šalje u istom pushu s izmjenom ploče.
Samo standardna biblioteka. Nikad force-push. Pokrećite odakle god unutar repozitorija.
"""
import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
FIELDS = ["id", "title", "status", "owner", "claimed", "heartbeat", "expires", "depends", "tokens"]
STATUSES = ("open", "claimed", "blocked", "done", "released")


def git(*args, check=True, cwd=None):
    r = subprocess.run(["git", *args], cwd=cwd or ROOT, capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode:
        sys.exit(f"git {' '.join(args)} failed:\n{r.stdout}{r.stderr}")
    return r


ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or ".")
TASKS = ROOT / "tasks"


def now():
    return dt.datetime.now(dt.timezone.utc)


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%MZ")


def parse_time(s):
    try:
        return dt.datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def read(tid):
    p = TASKS / f"{tid}.md"
    if not p.exists():
        return None
    head, _, body = p.read_text(encoding="utf-8").partition("\n---\n")
    meta = {}
    for line in head.splitlines():
        k, sep, v = line.partition(":")
        if sep and k.strip() in FIELDS:
            meta[k.strip()] = v.strip()
    meta["_body"] = body
    return meta


def write(meta):
    head = "\n".join(f"{k}: {meta.get(k, '')}" for k in FIELDS)
    body = meta.get("_body") or "\n## Log\n"
    (TASKS / f"{meta['id']}.md").write_text(head + "\n---\n" + body, encoding="utf-8", newline="\n")


def log(meta, who, text):
    body = meta.get("_body") or "\n## Log\n"
    if "## Log" not in body:
        body += "\n## Log\n"
    meta["_body"] = body.rstrip("\n") + f"\n- {stamp(now())} {who}: {text}\n"


def expired(meta):
    t = parse_time(meta.get("expires"))
    return meta.get("status") == "claimed" and t is not None and t < now()


def owner(args):
    who = args.who or git("config", "task.owner", check=False).stdout.strip()
    if not who:
        sys.exit("Say who you are: --as person/agent, or git config task.owner person/agent")
    return who


def pull():
    r = git("pull", "--rebase", "--autostash", check=False)
    if r.returncode:
        git("rebase", "--abort", check=False)
        sys.exit("git pull --rebase failed; resolve by hand first:\n" + r.stdout + r.stderr)


def publish(paths, msg, ids, verify):
    """Commit only `paths` and push. On a rejected push, rebase; a conflict in a task file means someone else changed
    it first: drop our commit and report. `verify()` re-checks the board after a clean rebase."""
    git("add", "--", *paths)
    if git("diff", "--cached", "--quiet", "--", *paths, check=False).returncode == 0:
        print("nothing to commit")
        return True
    git("commit", "-m", msg, "--only", "--", *paths)
    for _ in range(4):
        if git("push", check=False).returncode == 0:
            return True
        r = git("pull", "--rebase", "--autostash", check=False)
        if r.returncode:
            clash = git("diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
            git("rebase", "--abort", check=False)
            lost = [c for c in clash if any(c == f"tasks/{i}.md" for i in ids)]
            if lost:
                git("reset", "--keep", "HEAD~1")
                pull()
                for i in ids:
                    m = read(i)
                    if m:
                        print(f"LOST RACE on {i}: now {m.get('status')} by {m.get('owner') or '-'}")
                return False
            sys.exit(f"rebase conflict in {clash}; your commit is kept locally, resolve by hand and push")
        problem = verify()
        if problem:
            git("reset", "--keep", "HEAD~1")
            sys.exit(f"after rebase: {problem}; your commit was dropped")
    sys.exit("push kept failing; check `git status` and the network")


def cmd_list(a):
    if not a.no_pull:
        pull()
    rows = []
    for p in sorted(TASKS.glob("*.md")):
        if not ID_RE.match(p.stem) or p.stem.upper() == "README":
            continue
        m = read(p.stem)
        if not a.all and m.get("status") in ("done", "released"):
            continue
        st = m.get("status", "?") + (" (EXPIRED)" if expired(m) else "")
        rows.append((p.stem, st, m.get("owner", ""), m.get("heartbeat", ""), m.get("depends", ""), m.get("title", "")))
    if not rows:
        print("no tasks")
    w = max([len(r[0]) for r in rows] + [2])
    for r in rows:
        print(f"{r[0]:{w}s}  {r[1]:18s} {r[2]:24s} {r[3]:18s} {('after ' + r[4]) if r[4] else '':14s} {r[5]}")


def cmd_show(a):
    p = TASKS / f"{a.id}.md"
    print(p.read_text(encoding="utf-8") if p.exists() else f"no task {a.id}")


def cmd_new(a):
    who = owner(a)
    pull()
    for i in a.ids:
        if not ID_RE.match(i):
            sys.exit(f"bad id {i!r}")
        if read(i):
            sys.exit(f"task {i} already exists")
    TASKS.mkdir(exist_ok=True)
    t = now()
    for i in a.ids:
        m = {"id": i, "title": a.title or i, "status": "open", "owner": "", "claimed": "", "heartbeat": "",
             "expires": "", "depends": a.depends or "", "tokens": ""}
        m["_body"] = (a.body.strip() + "\n" if a.body else "") + "\n## Log\n"
        if a.claim:
            m.update(status="claimed", owner=who, claimed=stamp(t), heartbeat=stamp(t),
                     expires=stamp(t + dt.timedelta(hours=a.hours)))
        log(m, who, "created" + (" and claimed" if a.claim else ""))
        write(m)
    paths = [f"tasks/{i}.md" for i in a.ids] + (a.add or [])
    ok = publish(paths, f"task new {' '.join(a.ids)} ({who})", a.ids, lambda: None)
    print("created" if ok else "not created: ids taken; pull, re-plan and retry")
    sys.exit(0 if ok else 3)


def cmd_claim(a):
    who = owner(a)
    pull()
    m = read(a.id) or sys.exit(f"no task {a.id}")
    st = m.get("status")
    if st == "claimed" and m.get("owner") == who:
        print(f"{a.id} is already yours")
        return
    if st == "claimed" and not (a.takeover and expired(m)):
        sys.exit(f"{a.id} is claimed by {m.get('owner')} until {m.get('expires')}"
                 + ("; it has EXPIRED: add --takeover, and say so in the log" if expired(m) else ""))
    if st in ("done",):
        sys.exit(f"{a.id} is done")
    for dep in filter(None, (d.strip() for d in (m.get("depends") or "").split(","))):
        dm = read(dep)
        if not dm or dm.get("status") != "done":
            print(f"warning: depends on {dep}, which is {dm.get('status') if dm else 'missing'}")
    prev = m.get("owner")
    t = now()
    m.update(status="claimed", owner=who, claimed=stamp(t), heartbeat=stamp(t),
             expires=stamp(t + dt.timedelta(hours=a.hours)))
    log(m, who, f"claimed (took over from {prev}, expired)" if st == "claimed" else "claimed")
    write(m)

    def verify():
        n = read(a.id)
        return None if n and n.get("owner") == who else f"{a.id} changed remotely"

    ok = publish([f"tasks/{a.id}.md"], f"task claim {a.id} ({who})", [a.id], verify)
    print(f"CLAIMED {a.id}: start work" if ok else f"not claimed: do not start {a.id}")
    sys.exit(0 if ok else 3)


def update(a, status, verb, note, extra=None):
    who = owner(a)
    pull()
    m = read(a.id) or sys.exit(f"no task {a.id}")
    if m.get("owner") != who and not (status == "blocked" and m.get("status") == "open"):
        sys.exit(f"{a.id} is owned by {m.get('owner') or 'nobody'}, not {who}; claim it first")
    t = now()
    m["status"] = status
    m["heartbeat"] = stamp(t)
    m["expires"] = stamp(t + dt.timedelta(hours=getattr(a, "hours", 12))) if status == "claimed" else ""
    if extra:
        m.update(extra)
    log(m, who, f"{verb}: {note}" if note else verb)
    write(m)
    ok = publish([f"tasks/{a.id}.md"] + (getattr(a, "add", None) or []), f"task {verb} {a.id} ({who}): {note}"[:120],
                 [a.id], lambda: None)
    print(f"{verb} {a.id}" if ok else f"{verb} lost: {a.id} changed remotely, see `task.py show {a.id}`")
    sys.exit(0 if ok else 3)


def cmd_note(a):
    """Anyone may add a log line to any task (a question, a problem found in its output); status is unchanged."""
    who = owner(a)
    pull()
    m = read(a.id) or sys.exit(f"no task {a.id}")
    log(m, who, f"note: {a.note}")
    write(m)
    ok = publish([f"tasks/{a.id}.md"], f"task note {a.id} ({who}): {a.note}"[:120], [a.id], lambda: None)
    print("noted" if ok else "the task changed meanwhile: run the same command again")
    sys.exit(0 if ok else 3)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--as", dest="who")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list"); s.add_argument("--all", action="store_true"); s.add_argument("--no-pull", action="store_true")
    s = sub.add_parser("show"); s.add_argument("id")
    s = sub.add_parser("new"); s.add_argument("ids", nargs="+"); s.add_argument("--title"); s.add_argument("--body")
    s.add_argument("--depends"); s.add_argument("--claim", action="store_true"); s.add_argument("--add", nargs="*")
    s.add_argument("--hours", type=float, default=12)
    s = sub.add_parser("claim"); s.add_argument("id"); s.add_argument("--takeover", action="store_true")
    s.add_argument("--hours", type=float, default=12)
    for name in ("beat", "done", "release", "block"):
        s = sub.add_parser(name); s.add_argument("id"); s.add_argument("note", nargs="?", default="")
        s.add_argument("--add", nargs="*"); s.add_argument("--hours", type=float, default=12)
        if name == "done":
            s.add_argument("--tokens")
    s = sub.add_parser("note"); s.add_argument("id"); s.add_argument("note")
    for k in ("list", "show", "new", "claim", "beat", "done", "release", "block", "note"):
        sub.choices[k].add_argument("--as", dest="who", default=argparse.SUPPRESS)
    a = ap.parse_args()
    if not hasattr(a, "who"):
        a.who = None
    if a.cmd == "list":
        cmd_list(a)
    elif a.cmd == "show":
        cmd_show(a)
    elif a.cmd == "new":
        cmd_new(a)
    elif a.cmd == "claim":
        cmd_claim(a)
    elif a.cmd == "beat":
        update(a, "claimed", "beat", a.note)
    elif a.cmd == "done":
        update(a, "done", "done", a.note, {"tokens": a.tokens or ""})
    elif a.cmd == "release":
        update(a, "open", "release", a.note, {"owner": "", "claimed": ""})
    elif a.cmd == "block":
        update(a, "blocked", "block", a.note)
    elif a.cmd == "note":
        cmd_note(a)


if __name__ == "__main__":
    main()

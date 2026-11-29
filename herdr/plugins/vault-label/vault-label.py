import fcntl
import glob
import json
import os
import re
import subprocess

HERDR = os.environ.get("HERDR_BIN_PATH") or "herdr"
SOURCE = "vault-label"
GLYPH = "\U000f09ee"
HOME = os.path.expanduser("~")
STATE_HOME = os.environ.get("XDG_STATE_HOME") or os.path.join(HOME, ".local", "state")
PAIRS = os.path.join(STATE_HOME, "vault-project", "sessions")
STATE = os.path.join(STATE_HOME, "vault-label")
CODEX_HOME = os.environ.get("CODEX_HOME") or os.path.join(HOME, ".codex")


def herdr(*args):
    result = subprocess.run([HERDR, *args], capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def query(*args):
    out = herdr(*args)
    return json.loads(out)["result"] if out else None


def label(folder):
    return re.sub(r"-\d{8}$", "", os.path.basename(folder.rstrip("/")))


def parent(session):
    for path in glob.glob(os.path.join(CODEX_HOME, "sessions", "*", "*", "*", "rollout-*-" + session + ".jsonl")):
        try:
            with open(path) as f:
                return (json.loads(f.readline()).get("payload") or {}).get("parent_thread_id")
        except (OSError, ValueError, AttributeError):
            return None
    return None


def paired(session, codex):
    for _ in range(3):
        try:
            with open(os.path.join(PAIRS, session)) as f:
                return label(f.readline().strip())
        except OSError:
            session = parent(session) if codex else None
            if not session:
                return ""
    return ""


def report(kind, target, have, **want):
    for key, value in want.items():
        if value == (have or {}).get(key, ""):
            continue
        if value:
            herdr(kind, "report-metadata", target, "--source", SOURCE, "--token", key + "=" + value)
        else:
            herdr(kind, "report-metadata", target, "--source", SOURCE, "--clear-token", key)


os.makedirs(STATE, exist_ok=True)
lock = open(os.path.join(STATE, "lock"), "w")
fcntl.flock(lock, fcntl.LOCK_EX)

agents = query("agent", "list")
panes = query("pane", "list")
workspaces = query("workspace", "list")
if agents is None or panes is None or workspaces is None:
    raise SystemExit(0)

try:
    with open(os.path.join(STATE, "state.json")) as f:
        labels = json.load(f).get("labels", {})
except (OSError, ValueError):
    labels = {}

tokens = {pane["pane_id"]: pane.get("tokens") for pane in panes["panes"]}
cwds = {}
for pane in panes["panes"]:
    cwds.setdefault(pane["workspace_id"], pane.get("cwd") or "")

names = {}
for agent in agents["agents"]:
    session = (agent.get("agent_session") or {}).get("value")
    name = paired(session, agent.get("agent") == "codex") if session else ""
    if name and name not in names.setdefault(agent["workspace_id"], []):
        names[agent["workspace_id"]].append(name)
    report("pane", agent["pane_id"], tokens.get(agent["pane_id"]), vault=GLYPH + " " + name if name else "")

for workspace in workspaces["workspaces"]:
    wid, current = workspace["workspace_id"], workspace["label"]
    fallback = os.path.basename(cwds.get(wid, "")) or current
    vault = ", ".join(names.get(wid, []))
    if vault:
        labels.setdefault(wid, fallback if current.startswith(GLYPH) else current)
        want = GLYPH + " " + vault
    else:
        want = labels.pop(wid, None) or (fallback if current.startswith(GLYPH) else current)
    if current != want:
        herdr("workspace", "rename", wid, want)
    report("workspace", wid, workspace.get("tokens"), dir=labels.get(wid, ""))

alive = {workspace["workspace_id"] for workspace in workspaces["workspaces"]}
with open(os.path.join(STATE, "state.json.tmp"), "w") as f:
    json.dump({"labels": {wid: name for wid, name in labels.items() if wid in alive}}, f)
os.replace(os.path.join(STATE, "state.json.tmp"), os.path.join(STATE, "state.json"))

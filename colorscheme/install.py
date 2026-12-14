import json
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import build
import tomlkit
import tomllib

config = build.xdg("CONFIG", ".config")
backup = build.STATE / "backups" / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
current = build.STATE / "current"


def preserve(path):
    destination = backup / path.relative_to(path.anchor)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, destination, follow_symlinks=False)


def link(path, target):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() and path.readlink() == target:
        return
    if path.exists() or path.is_symlink():
        preserve(path)
    pending = path.with_name(path.name + ".pending")
    pending.unlink(missing_ok=True)
    pending.symlink_to(target)
    os.replace(pending, path)


def split_config(name):
    path = config / name
    if path.is_symlink():
        if path.resolve() != build.ROOT.parent / name:
            raise ValueError(f"Unexpected configuration link: {path}")
        preserve(path)
        path.unlink()
    path.mkdir(parents=True, exist_ok=True)


def json_theme(path, nested, theme="dotfiles"):
    value = json.loads(path.read_text()) if path.exists() else {}
    container = value.setdefault(nested, {}) if nested else value
    if container.get("theme") == theme:
        return
    container["theme"] = theme
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        preserve(path)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def codex_theme(path):
    original = path.read_text() if path.exists() else ""
    document = tomlkit.parse(original)
    document.setdefault("tui", {})["theme"] = "dotfiles"
    output = tomlkit.dumps(document)
    tomllib.loads(output)
    if output != original:
        if path.exists():
            preserve(path)
        path.write_text(output)


def install():
    if any(
        not (build.DATA / "sources" / family / source["commit"] / ".revision").is_file()
        for family, source in build.SOURCES.items()
    ):
        build.fetch()
    build.build()
    build.STATE.mkdir(parents=True, exist_ok=True)
    if not current.exists():
        current.symlink_to(build.DATA / "profiles/rose-pine/transparent")
    (build.STATE / "changed").touch()
    link(build.ROOT.parent / "nvim/theme.lua", current / "nvim.lua")
    split_config("helix")
    for name in ("config.toml", "languages.toml"):
        link(config / "helix" / name, build.ROOT.parent / "helix" / name)
    link(config / "helix/themes/dotfiles.toml", current / "helix.toml")
    split_config("ghostty")
    link(config / "ghostty/config", build.ROOT.parent / "ghostty/config")
    link(config / "ghostty/theme.conf", current / "ghostty.conf")
    link(config / "yazi/theme.toml", current / "yazi.toml")
    link(config / "herdr/config.toml", current / "herdr.toml")
    link(config / "opencode/themes/dotfiles.json", current / "opencode.json")
    json_theme(config / "opencode/tui.json", None)
    link(Path.home() / ".gemini/theme.json", current / "gemini.json")
    json_theme(
        Path.home() / ".gemini/settings.json",
        "ui",
        str(Path.home() / ".gemini/theme.json"),
    )
    codex = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    link(codex / "themes/dotfiles.tmTheme", current / "syntax.tmTheme")
    codex_theme(codex / "config.toml")
    for palette in build.palettes():
        name = palette["name"]
        link(
            config / "bat/themes" / ("dotfiles-" + name + ".tmTheme"),
            build.DATA / "profiles" / name / "opaque/syntax.tmTheme",
        )
    subprocess.run(["bat", "cache", "--build"], check=True)
    print("Installed theme links.")
    if backup.exists():
        print(f"Backups: {backup}")


if __name__ == "__main__":
    install()

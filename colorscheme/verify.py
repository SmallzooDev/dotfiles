import hashlib
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import build


def git_state():
    result = b""
    for args in (["status", "--porcelain"], ["diff", "--binary"]):
        result += subprocess.check_output(["git", *args], cwd=build.ROOT.parent)
    return hashlib.sha256(result).hexdigest()


with tempfile.TemporaryDirectory(prefix="dotfiles-theme-test-") as temporary:
    root = Path(temporary)
    data = root / "share/dotfiles-theme"
    state = root / "state/dotfiles-theme"
    binary = root / "bin"
    binary.mkdir()
    (binary / "ps").write_text("#!/bin/sh\nexit 0\n")
    (binary / "ps").chmod(0o755)
    shutil.copytree(build.DATA / "profiles", data / "profiles")
    env = dict(
        os.environ,
        XDG_DATA_HOME=str(root / "share"),
        XDG_STATE_HOME=str(root / "state"),
        XDG_CACHE_HOME=str(root / "cache"),
        PATH=str(binary) + ":/usr/bin:/bin",
    )
    before = git_state()
    command = [str(build.ROOT / "bin/theme")]
    duration = []
    for args in (
        ["catppuccin-latte", "--opaque"],
        ["--transparent"],
        ["lackluster-hack"],
        ["--opaque"],
    ):
        start = time.perf_counter()
        subprocess.run(command + args, env=env, check=True, capture_output=True)
        duration.append((time.perf_counter() - start) * 1000)
    target = state / "current"
    changed = state / "changed"
    snapshot = (
        target.readlink(),
        target.lstat().st_mtime_ns,
        changed.stat().st_mtime_ns,
    )
    subprocess.run(
        command + ["lackluster-hack", "--opaque"],
        env=env,
        check=True,
        capture_output=True,
    )
    assert snapshot == (
        target.readlink(),
        target.lstat().st_mtime_ns,
        changed.stat().st_mtime_ns,
    ), "Same-state request wrote files"
    for args in (
        ["unknown-theme"],
        ["../rose-pine"],
        ["--invalid"],
        ["rose-pine", "coolnight"],
        ["--opaque", "--transparent"],
        ["list", "extra"],
    ):
        result = subprocess.run(
            command + args, env=env, capture_output=True, check=False
        )
        assert result.returncode == 2, args
        assert target.readlink() == snapshot[0], "Invalid input changed selection"
    assert before == git_state(), "Switching changed Git state"
    original_data, original_palettes = build.DATA, build.palettes
    invalid = build.palettes()[0]
    invalid["terminal"]["background"] = "not-a-color"
    (data / "sources").symlink_to(build.DATA / "sources")
    build.DATA = data
    build.palettes = lambda: [invalid]
    original = (data / "profiles/rose-pine/opaque/ghostty.conf").read_bytes()
    try:
        build.build()
        raise AssertionError("Build accepted an invalid color")
    except ValueError as error:
        assert "invalid RGB color" in str(error), str(error)
    finally:
        build.DATA, build.palettes = original_data, original_palettes
    assert original == (data / "profiles/rose-pine/opaque/ghostty.conf").read_bytes()
    print("Build: invalid RGB rejected before publishing profiles")
    print(
        f"Shell: switching, no-op, invalid input and unchanged Git diff passed; {min(duration):.1f}-{max(duration):.1f} ms with apps closed"
    )
    env = dict(
        os.environ,
        XDG_CONFIG_HOME=str(root / "nvim-config"),
        XDG_CACHE_HOME=str(root / "nvim-cache"),
        XDG_STATE_HOME=str(root / "nvim-state"),
        DOTFILES_THEME_CODE=str(build.ROOT),
        DOTFILES_THEME_DATA=str(build.DATA),
    )
    selection = root / "nvim-config/nvim/theme.lua"
    selection.parent.mkdir(parents=True)
    profiles = sorted(build.DATA.glob("profiles/*/*/nvim.lua"))
    expected = {f"{palette['name']}/{mode}/nvim.lua" for palette in build.palettes() for mode in ("opaque", "transparent")}
    assert {path.relative_to(build.DATA / "profiles").as_posix() for path in profiles} == expected
    for profile in profiles:
        selection.unlink(missing_ok=True)
        selection.symlink_to(profile)
        subprocess.run(
            ["nvim", "--headless", "-u", "NONE", "-i", "NONE", "-l", str(build.ROOT / "verify.lua")],
            env=env,
            check=True,
        )
    print(f"Neovim: {len(profiles)} real lazy.nvim startups passed; one theme, native colors and transparency")

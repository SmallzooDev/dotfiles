import json
import os
import plistlib
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build
import install
import tomllib
from tomlkit.exceptions import ParseError


class ThemeRegression(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="theme-regression-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.backup = patch.object(install, "backup", self.root / "backups")
        self.backup.start()
        self.addCleanup(self.backup.stop)

    def test_codex_toml(self):
        path = self.root / "config.toml"
        for original in (
            '[tui] # interface\ntheme = "old"\n',
            'tui = { theme = "old", notifications = true }\n',
            'tui.theme = "old"\ntui.notifications = true\n',
            '[tui]\nnotifications = true\n',
            '',
        ):
            with self.subTest(original=original):
                path.write_text(original)
                expected = tomllib.loads(original)
                expected.setdefault("tui", {})["theme"] = "dotfiles"
                install.codex_theme(path)
                result = path.read_text()
                self.assertEqual(tomllib.loads(result), expected)
                if "# interface" in original:
                    self.assertIn("# interface", result)
                modified = path.stat().st_mtime_ns
                install.codex_theme(path)
                self.assertEqual(path.stat().st_mtime_ns, modified)
        path.write_text('[tui]\ntheme = "unterminated')
        with self.assertRaises(ParseError):
            install.codex_theme(path)
        self.assertEqual(path.read_text(), '[tui]\ntheme = "unterminated')

    def test_xdg_and_backup(self):
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": "relative"}):
            self.assertEqual(build.xdg("CONFIG", ".config"), Path.home() / ".config")
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.root)}):
            self.assertEqual(build.xdg("CONFIG", ".config"), self.root)
        path = self.root / "config.toml"
        path.write_text("original")
        install.preserve(path)
        self.assertEqual((install.backup / path.relative_to(path.anchor)).read_text(), "original")

    def native(self, commit, collect=False):
        output = self.root / "result"
        env = dict(
            os.environ,
            XDG_DATA_HOME=str(self.root / "share"),
            XDG_STATE_HOME=str(self.root / "state"),
            XDG_CACHE_HOME=str(self.root / "cache"),
            DOTFILES_THEME_CODE=str(build.ROOT),
            DOTFILES_THEME_NAME="catppuccin-mocha",
            DOTFILES_THEME_OUTPUT=str(output),
            TEST_COMMIT=commit,
            TEST_COLLECT="1" if collect else "0",
        )
        subprocess.run(
            ["nvim", "--headless", "-u", "NONE", "-i", "NONE", "-l", str(build.ROOT / "regression.lua")],
            env=env,
            check=True,
        )
        return output.read_text().strip()

    def source(self, commit):
        original = build.DATA / "sources/catppuccin" / build.SOURCES["catppuccin"]["commit"]
        target = self.root / "share/dotfiles-theme/sources/catppuccin" / commit
        shutil.copytree(original, target)
        return target

    def test_source_update_invalidates_cache(self):
        self.source("before")
        after = self.source("after")
        path = after / "lua/catppuccin/palettes/mocha.lua"
        original = path.read_text()
        self.assertIn('#f38ba8', original)
        path.write_text(original.replace('#f38ba8', '#123456'))
        self.assertEqual(self.native("before"), "#f38ba8")
        self.assertEqual(self.native("after"), "#123456")

    def test_collection_ignores_snapshot_ansi(self):
        self.source("original")
        result = json.loads(self.native("original", collect=True))
        self.assertEqual(result["terminal"][1], result["palette"]["red"])
        self.assertNotEqual(result["terminal"][1], "#654321")

    def test_official_terminal_extras(self):
        fields = {
            "background": "background", "foreground": "foreground",
            "cursor-color": "cursor", "selection-background": "selection_background",
            "selection-foreground": "selection_foreground",
        }
        for palette in build.palettes():
            source = palette["terminal_source"]
            if not source or source == "local":
                continue
            with self.subTest(theme=palette["name"]):
                family = palette["nvim"]["family"]
                path = build.DATA / "sources" / family / build.SOURCES[family]["commit"] / source
                actual = build.terminal_colors(palette, palette)
                for line in path.read_text().splitlines():
                    if "=" not in line or line.lstrip().startswith("#"):
                        continue
                    key, value = map(str.strip, line.split("=", 1))
                    value = shlex.split(value)[0]
                    if key in fields:
                        self.assertEqual(actual[fields[key]], "#" + value.lstrip("#").lower())
                    elif key == "palette":
                        index, value = value.split("=", 1)
                        self.assertEqual(actual["ansi"][int(index)], "#" + value.lstrip("#").lower())

    def test_missing_syntax_color_inherits(self):
        palette = next(p for p in build.palettes() if p["name"] == "github-dark")
        self.assertEqual(palette["highlights"]["@function.builtin"], {})
        for transparent in (False, True):
            with self.subTest(transparent=transparent):
                result = build.render(palette, transparent)
                helix = tomllib.loads(result["helix.toml"])
                self.assertNotIn("function.builtin", helix)
                self.assertEqual(helix["function"], palette["highlights"]["Function"]["fg"])
                textmate = plistlib.loads(result["syntax.tmTheme"].encode())["settings"]
                self.assertFalse(any(item.get("scope") == "support.function.builtin" for item in textmate))
                parent = next(item for item in textmate if item.get("scope") == "entity.name.function, support.function")
                self.assertEqual(parent["settings"]["foreground"], palette["highlights"]["Function"]["fg"])

    def test_diff_without_background(self):
        for palette in build.palettes():
            if palette["nvim"]["family"] != "lackluster":
                continue
            for transparent in (False, True):
                with self.subTest(theme=palette["name"], transparent=transparent):
                    highlights = palette["highlights"]
                    result = build.render(palette, transparent)
                    opencode = json.loads(result["opencode.json"])["theme"]
                    gemini = json.loads(result["gemini.json"])
                    for kind, group in (("Added", "DiffAdd"), ("Removed", "DiffDelete")):
                        self.assertNotIn("bg", highlights[group])
                        self.assertEqual(opencode["diff" + kind + "Bg"], "none")
                        self.assertEqual(opencode["diff" + kind + "LineNumberBg"], "none")
                        self.assertEqual(opencode["diff" + kind], highlights[group]["fg"])
                        self.assertEqual(opencode["diffHighlight" + kind], highlights["DiffText"]["fg"])
                        self.assertEqual(gemini["background"]["diff"][kind.lower()], "")
                    for key, group in (("minus-style", "DiffDelete"), ("plus-style", "DiffAdd")):
                        self.assertIn(f'{key} = "{highlights[group]["fg"]}" normal\n', result["delta.gitconfig"])

    def test_init_stops_after_install_failure(self):
        directory = self.root / "dotfiles/colorscheme"
        (directory / "bin").mkdir(parents=True)
        command = directory / "bin/theme"
        marker = self.root / "applied"
        command.write_text('#!/bin/sh\ntouch "$HOME/applied"\n')
        command.chmod(0o755)
        script = (build.ROOT.parent / "init.sh").read_text()
        script = script[script.index('bash "$HOME/dotfiles/colorscheme/install.sh"'):]
        for status in (37, 0):
            with self.subTest(status=status):
                (directory / "install.sh").write_text(f"exit {status}\n")
                result = subprocess.run(["bash", "-c", script], env=dict(os.environ, HOME=str(self.root)))
                self.assertEqual(result.returncode, status)
                self.assertEqual(marker.exists(), status == 0)

    def test_tmux_popup_loads_theme_environment(self):
        directory = self.root / "dotfiles/colorscheme"
        directory.mkdir(parents=True)
        (directory / "env.sh").symlink_to(build.ROOT / "env.sh")
        binary = self.root / "bin"
        binary.mkdir()
        command = binary / "lazygit"
        command.write_text('#!/bin/sh\nprintf "%s\\n" "$LG_CONFIG_FILE"\n')
        command.chmod(0o755)
        line = next(line for line in (build.ROOT.parent / ".tmux.conf").read_text().splitlines() if line.startswith("bind g "))
        popup = shlex.split(line)[-1]
        state = self.root / "local state"
        env = dict(os.environ, HOME=str(self.root), XDG_STATE_HOME=str(state), PATH=str(binary) + ":/usr/bin:/bin")
        env.pop("LG_CONFIG_FILE", None)
        result = subprocess.run(["/bin/zsh", "-c", popup], env=env, text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.strip(), f"{self.root}/dotfiles/lazygit/config.yml,{state}/dotfiles-theme/current/lazygit.yml")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
import argparse
import hashlib
import io
import json
import os
import plistlib
import re
import shlex
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

import tomlkit
import tomllib

ROOT = Path(__file__).resolve().parent


def xdg(kind, default):
    path = Path(os.environ.get("XDG_" + kind + "_HOME") or Path.home() / default)
    return path if path.is_absolute() else Path.home() / default


DATA = xdg("DATA", ".local/share") / "dotfiles-theme"
STATE = xdg("STATE", ".local/state") / "dotfiles-theme"
CACHE = xdg("CACHE", ".cache") / "dotfiles-theme"
SOURCES = json.loads((ROOT / "sources.json").read_text())


def lua(value):
    if isinstance(value, dict):
        return (
            "{ "
            + ", ".join(f"[{json.dumps(k)}] = {lua(v)}" for k, v in value.items())
            + " }"
        )
    if isinstance(value, list):
        return "{ " + ", ".join(map(lua, value)) + " }"
    return json.dumps(value)


def palettes():
    return [
        json.loads(path.read_text())
        for path in sorted((ROOT / "palettes").glob("*.json"))
    ]


def fetch():
    for family, source in SOURCES.items():
        archive = CACHE / (source["commit"] + ".tar.gz")
        archive.parent.mkdir(parents=True, exist_ok=True)
        content = (
            archive.read_bytes()
            if archive.exists()
            else urllib.request.urlopen(source["url"], timeout=60).read()
        )
        if hashlib.sha256(content).hexdigest() != source["sha256"]:
            raise ValueError(f"{family}: archive checksum mismatch")
        archive.write_bytes(content)
        target = DATA / "sources" / family / source["commit"]
        with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as tar:
            for item in tar:
                path = Path(*Path(item.name).parts[1:])
                if not path.parts or not item.isfile():
                    continue
                if path.is_absolute() or ".." in path.parts:
                    raise ValueError(f"Unsafe archive path: {path}")
                destination = target / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(tar.extractfile(item).read())
        (target / ".revision").write_text(source["commit"] + "\n")
        print(f"{family}: {source['commit']}")


def check_sources():
    for family, source in SOURCES.items():
        origin = DATA / "sources" / family / source["commit"]
        if (
            not (origin / ".revision").exists()
            or (origin / ".revision").read_text().strip() != source["commit"]
        ):
            raise ValueError(f"{family}: run python3 {ROOT}/build.py fetch first")


def collect():
    check_sources()
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary) / "palette.json"
        for palette in palettes():
            env = dict(
                os.environ,
                DOTFILES_THEME_NAME=palette["name"],
                DOTFILES_THEME_CODE=str(ROOT),
                DOTFILES_THEME_OUTPUT=str(output),
            )
            subprocess.run(
                [
                    "nvim",
                    "--headless",
                    "-u",
                    "NONE",
                    "-i",
                    "NONE",
                    "-l",
                    str(ROOT / "collect.lua"),
                ],
                env=env,
                check=True,
            )
            result = json.loads(output.read_text())
            palette["palette"] = result["palette"]
            palette["highlights"] = result["highlights"]
            palette["terminal"] = terminal_colors(palette, result)
            (ROOT / "palettes" / (palette["name"] + ".json")).write_text(
                json.dumps(palette, indent=2, sort_keys=True) + "\n"
            )


def terminal_colors(palette, result):
    source = palette["terminal_source"]
    if source == "local":
        return palette["terminal"]
    if source:
        family = palette["nvim"]["family"]
        path = DATA / "sources" / family / SOURCES[family]["commit"] / source
    else:
        path = None
    values, indexed = {}, {}
    if path:
        for line in path.read_text().splitlines():
            if "=" not in line or line.lstrip().startswith("#"):
                continue
            key, value = map(str.strip, line.split("=", 1))
            value = value.strip('"')
            if key == "palette":
                index, value = value.split("=", 1)
                indexed[int(index)] = "#" + value.lstrip("#").lower()
            elif re.fullmatch(r"#?[0-9a-fA-F]{6}", value):
                values[key] = "#" + value.lstrip("#").lower()
    else:
        indexed = dict(enumerate(result["terminal"]))
        if palette["nvim"]["family"] == "rose-pine":
            for index, key in {2: "foam", 4: "pine", 10: "foam", 12: "pine"}.items():
                indexed[index] = result["palette"][key]
    normal = result["highlights"]["Normal"]
    visual = result["highlights"]["Visual"]
    return {
        "background": values.get("background", normal["bg"]),
        "foreground": values.get("foreground", normal["fg"]),
        "cursor": values.get("cursor-color", normal["fg"]),
        "selection_background": values.get(
            "selection-background",
            visual.get("bg", result["highlights"]["CursorLine"].get("bg")),
        ),
        "selection_foreground": values.get("selection-foreground", normal["fg"]),
        "ansi": [indexed[index] for index in range(16)],
        "indexed": {
            str(index): color for index, color in indexed.items() if index > 15
        },
    }


def render(p, transparent):
    t, h = p["terminal"], p["highlights"]
    bg, fg, ansi = t["background"], t["foreground"], t["ansi"]
    selected, cursor = t["selection_background"], t["cursor"]
    color = lambda group, key="fg": h[group][key]
    muted, panel = color("Comment"), color("NormalFloat", "bg")
    red, green, yellow, blue, magenta, cyan = ansi[1:7]
    reset = "reset" if transparent else bg
    current = STATE / "current"
    terminal_bg = color("Normal", "bg") if p["name"] == "lackluster-hack" else bg
    values = {
        "background": terminal_bg,
        "foreground": fg,
        "cursor-color": cursor,
        "cursor-text": bg,
        "selection-background": selected,
        "selection-foreground": t["selection_foreground"],
    }
    terminal = "\n".join(f"{k} = {v}" for k, v in values.items()) + "\n"
    terminal += "".join(
        f"palette = {i}={c}\n" for i, c in [*enumerate(ansi), *t["indexed"].items()]
    )
    opacity, blur = (0.7, 20) if transparent else (1, 0)
    result = {
        "rex.theme": terminal,
        "ghostty.conf": terminal
        + f"background-opacity = {opacity}\nbackground-opacity-cells = true\nbackground-blur = {blur}\n",
    }
    def tmux_style(match):
        foreground, separator, background = match.groups()
        if background == "default":
            return f"#[fg={foreground}{separator}bg=default{separator}noreverse]"
        if foreground == "default":
            foreground = fg
        return f"#[fg={background}{separator}bg={foreground}{separator}reverse]"

    result["tmux.conf"] = re.sub(
        r"#\[fg=([^,#]+)(#?,)bg=([^\]]+)\]",
        tmux_style,
        (ROOT / "tmux.conf").read_text(),
    )
    wezterm = {
        "colors": {
            "foreground": fg,
            "background": terminal_bg,
            "cursor_bg": cursor,
            "cursor_fg": bg,
            "cursor_border": cursor,
            "selection_bg": selected,
            "selection_fg": t["selection_foreground"],
            "ansi": ansi[:8],
            "brights": ansi[8:],
            "indexed": {int(index): color for index, color in t["indexed"].items()},
        },
        "window_background_opacity": opacity,
        "text_background_opacity": opacity,
        "macos_window_background_blur": blur,
    }
    result["wezterm.lua"] = "return " + lua(wezterm) + "\n"
    result["nvim.lua"] = "return " + lua({"name": p["name"], "transparent": transparent}) + "\n"
    result["name"] = p["name"] + "\n"
    result["mode"] = ("transparent" if transparent else "opaque") + "\n"
    result["appearance"] = p["nvim"]["background"] + "\n"
    lazygit = {
        "activeBorderColor": [blue, "bold"],
        "inactiveBorderColor": [muted],
        "searchingActiveBorderColor": [magenta, "bold"],
        "optionsTextColor": [cyan],
        "selectedLineBgColor": [selected],
        "inactiveViewSelectedLineBgColor": [panel],
        "cherryPickedCommitFgColor": [bg],
        "cherryPickedCommitBgColor": [magenta],
        "markedBaseCommitFgColor": [bg],
        "markedBaseCommitBgColor": [yellow],
        "unstagedChangesColor": [red],
        "defaultFgColor": [fg],
    }
    delta_command = f"delta --config={shlex.quote(str(current / 'delta.gitconfig'))} --paging=never"
    result["lazygit.yml"] = json.dumps({
        "gui": {"theme": lazygit},
        "git": {"diffRenderers": [
            {"command": delta_command},
            {"command": delta_command + " --side-by-side --width={{width}}", "name": "delta side-by-side"},
        ]},
    }, indent=2) + "\n"
    fzf = {
        "fg": fg,
        "bg": "-1" if transparent else bg,
        "hl": magenta,
        "fg+": fg,
        "bg+": selected,
        "hl+": magenta,
        "info": muted,
        "prompt": cyan,
        "pointer": magenta,
        "marker": green,
        "spinner": cyan,
        "header": muted,
        "border": muted,
        "label": fg,
    }
    result["fzf.conf"] = (
        "--color=" + ",".join(f"{key}:{value}" for key, value in fzf.items()) + "\n"
    )
    syntax = {
        "comment": "Comment",
        "string": "String",
        "constant.numeric": "Number",
        "constant.builtin.boolean": "Boolean",
        "constant": "Constant",
        "variable": "Identifier",
        "keyword": "Keyword",
        "type": "Type",
        "function": "Function",
        "operator": "Operator",
        "punctuation": "Delimiter",
        "namespace": "PreProc",
        "special": "Special",
        "keyword.control.return": "@keyword.return",
        "keyword.control.exception": "@keyword.exception",
        "variable.parameter": "@variable.parameter",
        "type.builtin": "@type.builtin",
        "function.builtin": "@function.builtin",
        "constant.character.escape": "@string.escape",
    }
    helix = {key: color(group) for key, group in syntax.items() if "fg" in h[group]}
    helix.update(
        {
            "ui.background": {"fg": fg, **({} if transparent else {"bg": bg})},
            "ui.text": fg,
            "ui.text.focus": {"fg": fg, "bg": selected},
            "ui.selection": {"bg": selected},
            "ui.cursor": {"fg": bg, "bg": cursor},
            "ui.cursor.match": {"bg": selected},
            "ui.cursorline.primary": {"bg": color("CursorLine", "bg")},
            "ui.linenr": muted,
            "ui.linenr.selected": fg,
            "ui.statusline": {"fg": fg, "bg": color("StatusLine", "bg")},
            "ui.statusline.inactive": {"fg": muted, "bg": panel},
            "ui.popup": {"fg": fg, "bg": panel},
            "ui.menu": {"fg": fg, "bg": panel},
            "ui.menu.selected": {"fg": fg, "bg": selected},
            "ui.help": {"fg": fg, "bg": panel},
            "ui.window": muted,
            "ui.virtual.whitespace": muted,
            "ui.virtual.indent-guide": muted,
            "diagnostic.error": {"underline": {"color": red, "style": "curl"}},
            "diagnostic.warning": {"underline": {"color": yellow, "style": "curl"}},
            "error": red,
            "warning": yellow,
            "info": blue,
            "hint": cyan,
            "diff.plus": green,
            "diff.minus": red,
            "diff.delta": yellow,
        }
    )
    result["helix.toml"] = tomlkit.dumps(helix)
    tm = [
        {
            "settings": {
                "background": bg,
                "foreground": fg,
                "caret": cursor,
                "selection": selected,
            }
        }
    ]
    scopes = {
        "comment": "Comment",
        "string": "String",
        "constant.numeric": "Number",
        "constant.language": "Boolean",
        "constant, variable.other.constant": "Constant",
        "variable": "Identifier",
        "keyword, storage": "Keyword",
        "entity.name.type, support.type, storage.type": "Type",
        "entity.name.function, support.function": "Function",
        "keyword.operator": "Operator",
        "punctuation": "Delimiter",
        "meta.preprocessor": "PreProc",
        "constant.character.escape, entity.name.tag": "Special",
        "invalid": "Error",
        "keyword.control.return": "@keyword.return",
        "keyword.control.exception": "@keyword.exception",
        "variable.parameter": "@variable.parameter",
        "support.type.builtin": "@type.builtin",
        "support.function.builtin": "@function.builtin",
        "constant.character.escape": "@string.escape",
    }
    for scope, group in scopes.items():
        if "fg" in h[group]:
            tm.append({"scope": scope, "settings": {"foreground": color(group)}})
    result["syntax.tmTheme"] = plistlib.dumps(
        {"name": "dotfiles-" + p["name"], "settings": tm}
    ).decode()
    result["bat.conf"] = "--theme=dotfiles-" + p["name"] + "\n"
    def diff_style(group, bold=False):
        highlight = h[group]
        foreground = "syntax" if "bg" in highlight else f'"{highlight["fg"]}"'
        background = f'"{highlight["bg"]}"' if "bg" in highlight else "normal"
        return f'{foreground} {"bold " if bold else ""}{background}'

    delta = {
        "syntax-theme": "dotfiles-" + p["name"],
        "dark" if p["nvim"]["background"] == "dark" else "light": "true",
        "file-style": f'"{cyan}" bold ul',
        "file-decoration-style": f'"{muted}"',
        "commit-decoration-style": f'"{muted}"',
        "hunk-header-style": "line-number syntax bold",
        "hunk-header-decoration-style": f'"{fg}" box',
        "line-numbers-left-style": f'"{muted}"',
        "line-numbers-right-style": f'"{magenta}"',
        "line-numbers-minus-style": f'"{red}"',
        "line-numbers-plus-style": f'"{green}"',
        "minus-style": diff_style("DiffDelete"),
        "plus-style": diff_style("DiffAdd"),
        "minus-emph-style": diff_style("DiffDelete", bold=True),
        "plus-emph-style": diff_style("DiffAdd", bold=True),
    }
    result["delta.gitconfig"] = "[delta]\n" + "".join(
        f"\t{k} = {v}\n" for k, v in delta.items()
    )
    style = lambda foreground, background=None: {
        "fg": foreground,
        **({"bg": background} if background else {}),
    }
    yazi = {
        "app": {"overall": style(fg, reset)},
        "mgr": {
            "cwd": style(cyan),
            "border_style": style(muted),
            "find_keyword": style(magenta),
            "find_position": style(fg),
            "syntect_theme": str(current / "syntax.tmTheme"),
        },
        "tabs": {"active": style(bg, blue), "inactive": style(fg, panel)},
        "indicator": {
            "parent": style(fg, selected),
            "current": style(fg, selected),
            "preview": {"underline": True},
        },
        "status": {"overall": style(fg, reset)},
        "input": {
            "border": style(blue),
            "title": style(blue),
            "value": style(fg),
            "selected": style(fg, selected),
        },
        "cmp": {
            "border": style(blue),
            "active": style(fg, selected),
            "inactive": style(fg),
        },
        "help": {
            "border": style(blue),
            "on": style(magenta),
            "run": style(cyan),
            "desc": style(fg),
            "hovered": style(fg, selected),
            "footer": style(muted),
        },
        "notify": {
            "title_info": style(blue),
            "title_warn": style(yellow),
            "title_error": style(red),
        },
        "filetype": {"rules": [{"url": "*/", "fg": blue}, {"url": "*", "fg": fg}]},
    }
    result["yazi.toml"] = tomlkit.dumps(yazi)
    herdr_name = {
        "rose-pine": "rose-pine",
        "catppuccin-mocha": "catppuccin",
        "catppuccin-latte": "catppuccin-latte",
        "coolnight": "tokyo-night",
    }.get(p["name"], "terminal")
    herdr = tomlkit.parse((ROOT.parent / "herdr/config.toml").read_text())
    herdr["theme"]["name"] = herdr_name
    herdr_bg = "reset" if transparent else terminal_bg
    herdr["theme"]["custom"] = {"panel_bg": herdr_bg, "sidebar_bg": herdr_bg}
    result["herdr.toml"] = tomlkit.dumps(herdr)
    opencode = {
        "primary": blue,
        "secondary": cyan,
        "accent": magenta,
        "error": red,
        "warning": yellow,
        "success": green,
        "info": cyan,
        "text": fg,
        "textMuted": muted,
        "background": "none" if transparent else bg,
        "backgroundPanel": panel,
        "backgroundElement": selected,
        "border": muted,
        "borderActive": blue,
        "borderSubtle": panel,
        "diffAdded": green if "bg" in h["DiffAdd"] else color("DiffAdd"),
        "diffRemoved": red if "bg" in h["DiffDelete"] else color("DiffDelete"),
        "diffContext": muted,
        "diffHunkHeader": cyan,
        "diffHighlightAdded": green if "bg" in h["DiffText"] else color("DiffText"),
        "diffHighlightRemoved": red if "bg" in h["DiffText"] else color("DiffText"),
        "diffAddedBg": h["DiffAdd"].get("bg", "none"),
        "diffRemovedBg": h["DiffDelete"].get("bg", "none"),
        "diffContextBg": "none" if transparent else bg,
        "diffLineNumber": muted,
        "diffAddedLineNumberBg": h["DiffAdd"].get("bg", "none"),
        "diffRemovedLineNumberBg": h["DiffDelete"].get("bg", "none"),
        "markdownText": fg,
        "markdownHeading": blue,
        "markdownLink": cyan,
        "markdownLinkText": cyan,
        "markdownCode": color("String"),
        "markdownBlockQuote": muted,
        "markdownEmph": yellow,
        "markdownStrong": yellow,
        "markdownHorizontalRule": muted,
        "markdownListItem": blue,
        "markdownListEnumeration": magenta,
        "markdownImage": cyan,
        "markdownImageText": cyan,
        "markdownCodeBlock": fg,
    }
    for key, group in {
        "Comment": "Comment",
        "Keyword": "Keyword",
        "Function": "Function",
        "Variable": "Identifier",
        "String": "String",
        "Number": "Number",
        "Type": "Type",
        "Operator": "Operator",
        "Punctuation": "Delimiter",
    }.items():
        opencode["syntax" + key] = color(group)
    result["opencode.json"] = (
        json.dumps(
            {"$schema": "https://opencode.ai/theme.json", "theme": opencode}, indent=2
        )
        + "\n"
    )
    gemini = {
        "name": "dotfiles",
        "type": "custom",
        "text": {
            "primary": fg,
            "secondary": muted,
            "link": cyan,
            "accent": blue,
            "response": fg,
        },
        "background": {
            "primary": "" if transparent else bg,
            "diff": {
                "added": h["DiffAdd"].get("bg", ""),
                "removed": h["DiffDelete"].get("bg", ""),
            },
        },
        "border": {"default": muted},
        "status": {"success": green, "warning": yellow, "error": red},
        "ui": {
            "comment": muted,
            "symbol": color("Operator"),
            "active": blue,
            "focus": magenta,
            "gradient": [blue, cyan, magenta],
        },
    }
    result["gemini.json"] = json.dumps(gemini, indent=2) + "\n"
    return result


def build():
    check_sources()
    DATA.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DATA, prefix=".build-") as temporary:
        staging = Path(temporary)
        count = 0
        for palette in palettes():
            if len(palette["terminal"]["ansi"]) != 16:
                raise ValueError(f"{palette['name']}: expected 16 ANSI colors")
            terminal = palette["terminal"]
            colors = [
                terminal[key]
                for key in (
                    "background",
                    "foreground",
                    "cursor",
                    "selection_background",
                    "selection_foreground",
                )
            ]
            colors += terminal["ansi"] + list(terminal["indexed"].values())
            colors += [
                value
                for highlight in palette["highlights"].values()
                for value in highlight.values()
            ]
            if any(not re.fullmatch(r"#[0-9a-fA-F]{6}", color) for color in colors):
                raise ValueError(f"{palette['name']}: invalid RGB color")
            for transparent in (False, True):
                mode = "transparent" if transparent else "opaque"
                target = staging / palette["name"] / mode
                target.mkdir(parents=True)
                for name, content in render(palette, transparent).items():
                    if name.endswith(".toml"):
                        tomllib.loads(content)
                    if name.endswith(".json") or name == "lazygit.yml":
                        json.loads(content)
                    if name.endswith(".tmTheme"):
                        plistlib.loads(content.encode())
                    (target / name).write_text(content)
                count += 1
        for source in staging.rglob("*"):
            if source.is_file():
                destination = DATA / "profiles" / source.relative_to(staging)
                destination.parent.mkdir(parents=True, exist_ok=True)
                os.replace(source, destination)
    print(f"Built {count} profiles in {DATA / 'profiles'}")
    subprocess.run(
        [
            "nvim",
            "--headless",
            "-u",
            "NONE",
            "-i",
            "NONE",
            "-l",
            str(ROOT / "warm.lua"),
        ],
        env=dict(
            os.environ, DOTFILES_THEME_CODE=str(ROOT), DOTFILES_THEME_DATA=str(DATA)
        ),
        check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("fetch", "collect", "build"))
    args = parser.parse_args()
    {"fetch": fetch, "collect": collect, "build": build}[args.command]()

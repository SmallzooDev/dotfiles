#!/usr/bin/env bash

# script from https://github.com/johngrib/dotfiles

INDENT='.   '
INDENT2="$INDENT$INDENT"
INDENT3="$INDENT2$INDENT"
BACKUP_DIR="$HOME/.backup-dotfiles"

mkdir -p "$BACKUP_DIR"


echo -e "\n각종 dotfile들의 symlink를 연결합니다."
create_symlink() {
    src=$1
    dest=$2

    if [ -L "$dest" ] && [ "$(readlink "$dest")" = "$src" ]; then
        echo -e "\n$INDENT $dest 는 이미 연결되어 있습니다."
        return 0
    fi

    if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
        ln -s "$src" "$dest"
        echo -e "\n$INDENT $dest 연결 완료."
        return 0
    fi

    echo -e "\n$INDENT $dest 가 이미 있습니다."
    read -p "$INDENT2 $dest 를 symlink로 replace 하시겠습니까? (y/n): " user_input
    if [ "$user_input" == "y" ]; then
        mv "$dest" "$BACKUP_DIR/"
        ln -s "$src" "$dest"
        echo "$INDENT3 $dest 가 연결되었습니다. 원본은 $BACKUP_DIR 에 백업되었습니다."
    else
        echo "$INDENT3 $dest 는 건너뜁니다."
    fi
}

create_symlink "$HOME/dotfiles/.zshrc" ~/.zshrc
create_symlink "$HOME/dotfiles/.zprofile" ~/.zprofile
create_symlink "$HOME/dotfiles/.ideavimrc" ~/.ideavimrc
create_symlink "$HOME/dotfiles/.tmux.conf" ~/.tmux.conf
create_symlink "$HOME/dotfiles/.wezterm.lua" ~/.wezterm.lua

mkdir -p ~/.config
create_symlink "$HOME/dotfiles/nvim" ~/.config/nvim
create_symlink "$HOME/dotfiles/karabiner" ~/.config/karabiner
# create_symlink "$HOME/dotfiles/aerospace" ~/.config/aerospace
[ -L ~/.config/yazi ] && rm ~/.config/yazi
mkdir -p ~/.config/yazi
create_symlink "$HOME/dotfiles/yazi/yazi.toml" ~/.config/yazi/yazi.toml
create_symlink "$HOME/dotfiles/yazi/keymap.toml" ~/.config/yazi/keymap.toml
create_symlink "$HOME/dotfiles/helix" ~/.config/helix
create_symlink "$HOME/dotfiles/ghostty" ~/.config/ghostty
create_symlink "$HOME/dotfiles/starship.toml" ~/.config/starship.toml
mkdir -p ~/.config/herdr
create_symlink "$HOME/dotfiles/herdr/config.toml" ~/.config/herdr/config.toml
mkdir -p "$HOME/Library/Application Support/lazygit"
create_symlink "$HOME/dotfiles/lazygit/config.yml" "$HOME/Library/Application Support/lazygit/config.yml"
mkdir -p ~/.config/bat/themes
create_symlink "$HOME/dotfiles/colorscheme/rose-pine/rose-pine.tmTheme" ~/.config/bat/themes/rose-pine.tmTheme
bat cache --build

[ -e "$HOME/dotfiles/colorscheme/current" ] || ln -sfn rose-pine "$HOME/dotfiles/colorscheme/current"
"$HOME/dotfiles/colorscheme/bin/theme" "$(basename "$(readlink "$HOME/dotfiles/colorscheme/current")")" >/dev/null 2>&1 || true

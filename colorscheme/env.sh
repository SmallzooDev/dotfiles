dotfiles_theme_state="${XDG_STATE_HOME:-$HOME/.local/state}"
case "$dotfiles_theme_state" in /*) ;; *) dotfiles_theme_state="$HOME/.local/state" ;; esac
export LG_CONFIG_FILE="$HOME/dotfiles/lazygit/config.yml,$dotfiles_theme_state/dotfiles-theme/current/lazygit.yml"
export FZF_DEFAULT_OPTS_FILE="$dotfiles_theme_state/dotfiles-theme/current/fzf.conf"
export BAT_CONFIG_PATH="$dotfiles_theme_state/dotfiles-theme/current/bat.conf"
unset dotfiles_theme_state

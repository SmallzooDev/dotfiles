# colorscheme

`theme` 하나로 `coolnight`, `catppuccin-mocha`, `rose-pine`을 전환한다.

    theme
    theme rose-pine

`current` 심링크가 활성 테마다. `themes.lua`는 WezTerm과 Neovim의 테마 이름을 한곳에서 관리하고, Ghostty는 각 테마 디렉터리의 작은 설정을 읽는다. Helix는 전환 스크립트가 대응하는 내장 테마를 적용한다.

Catppuccin Mocha와 Rosé Pine은 WezTerm·Ghostty의 내장 테마와 Neovim의 공식 플러그인을 사용한다. tmux와 Starship은 터미널 ANSI 팔레트를 사용하고 Herdr는 `terminal` 테마를 사용한다. Yazi는 별도 테마 설정 없이 기본값을 사용한다.

lazygit과 delta는 `theme` 전환과 별개로 Rosé Pine을 사용한다. `lazygit/config.yml:1`의 `gui.theme`은 [공식 lazygit 테마](https://github.com/rose-pine/lazygit/blob/main/themes/rose-pine.yml)를 바탕으로 한다. 선택 배경에는 Rosé Pine의 `highlight_med`를 사용한다. `colorscheme/rose-pine/delta.gitconfig:1`의 `[delta]`는 [공식 delta 테마](https://github.com/rose-pine/delta/blob/main/dist/rose-pine.gitconfig)와 [문법 테마](https://github.com/rose-pine/tm-theme/blob/main/dist/rose-pine.tmTheme)를 연결한다. `init.sh:61`에서 문법 테마를 bat 설정에 연결하고 `bat cache --build`로 캐시를 만든다.

WezTerm, tmux, Helix는 즉시 반영되고 Neovim은 포커스를 되찾을 때 반영된다. Ghostty는 `⌘⇧,`로 다시 읽는다.

테마를 추가하려면 `themes.lua`, `<name>/ghostty.conf`, `bin/theme`의 Helix 내장 테마 매핑을 추가하고 필요한 Neovim 플러그인을 등록한다.

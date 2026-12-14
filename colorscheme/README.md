# 테마 전환하기

`theme` 명령으로 이 Mac의 터미널과 CLI 앱에서 28개 테마를 선택한다. 팔레트와 변환 코드는 dotfiles에서 관리한다. 선택 상태와 생성 파일은 저장소 밖에 둔다.

## 준비하기

Python 3.11 이상, Neovim, bat, jq가 필요하다. Ghostty의 셀 배경 투명도는 1.4.0에서 확인했다. Rex에서 shell 전환을 받으려면 `Settings > General > Remote Control`을 켠다.

```sh
bash ~/dotfiles/colorscheme/install.sh
source ~/dotfiles/colorscheme/env.sh
theme apply
```

설치 때 공개 원본의 고정 커밋과 SHA-256을 확인한다. TOML 편집용 `tomlkit`은 `~/.local/share/dotfiles-theme/venv`에 설치한다. 테마 전환에는 Python과 이 가상환경을 사용하지 않는다. 기존 설정은 `~/.local/state/dotfiles-theme/backups`에 절대경로의 구조를 보존해 저장한다. Neovim 원본 테마와 bat 캐시를 미리 준비한다. 이미 열려 있던 CLI 앱은 최초 연결 뒤 한 번 다시 연다.

## 전환하기

```sh
theme list
theme catppuccin-mocha
theme github-dark --opaque
theme --transparent
theme --opaque
theme status
theme apply
```

테마만 지정하면 현재 투명 모드를 유지한다. 모드만 지정하면 현재 테마를 유지한다. 같은 상태를 다시 선택하면 파일 쓰기와 앱 갱신을 생략한다. `theme apply`는 현재 선택을 다시 적용한다.

투명 모드는 Ghostty와 WezTerm의 불투명도 `0.7`, blur `20`을 사용한다. 앱마다 blur의 단위와 결과는 다르다. 불투명 모드에서는 불투명도 `1`, blur `0`을 사용한다. Neovim의 기본 배경은 비우되 선택 영역과 diff 배경은 유지한다. 터미널의 셀 배경 투명도로 이 색상도 함께 합성한다.

Rex 창의 투명도와 blur는 앱에서 조정한다. Rex가 꺼져 있을 때 바꾼 테마는 앱을 연 뒤 `theme apply`로 반영한다.

## 적용 확인하기

Ghostty는 공개 AppleScript action으로 다시 읽는다. WezTerm은 내장 파일 알림을 사용한다. Neovim은 다음 실행에서 선택한 테마를 읽는다. 추가 daemon과 polling은 없다. shell prompt에서 테마 명령을 실행하지 않는다.

Neovim의 `plugins/colorscheme.lua`는 Git에서 제외한 `nvim/theme.lua`를 읽는다. 이 링크는 현재 선택의 `nvim.lua`를 가리킨다. 파일에는 `name`과 `transparent` 두 값만 들어 있다. 원본 플러그인 설정은 `nvim/lua/smallzoodev/colorscheme.lua`에서 관리한다. 사용자 highlight는 `plugins/colorscheme.lua`에서 관리한다. 시작할 때 선택한 플러그인만 로드하며 Zenbones는 필요한 Lush도 로드한다. 실행 중인 Neovim에는 변경을 요청하지 않는다.

투명 모드는 본문, 상단 경로와 하단 상태줄, 문서와 LSP 팝업, 자동완성 메뉴, fzf의 바탕 배경에 적용한다. 글자색과 선택 항목, diff 강조는 유지한다. Neovim 안의 fzf에는 터미널 기본 배경을 명시한다. 배경 처리는 시작할 때 한 번 적용하며 불투명 모드에서는 원본 highlight를 유지한다.

lazygit은 포커스가 돌아오면 설정을 다시 읽는다. Helix는 SIGUSR1을 받는다. Yazi는 `app:theme`를 받는다. Herdr는 `server reload-config`를 받는다. fzf, bat, delta와 AI CLI의 생성 파일은 다음 실행에서 읽는다. Starship, tmux, bottom처럼 ANSI 색상을 쓰는 항목은 터미널 팔레트를 따른다.

delta는 원본 테마의 추가와 삭제 줄 색을 유지한다. 변경된 단어는 같은 줄 색에 굵은 글씨를 더해 표시한다. 별도의 DiffText 색은 사용하지 않는다.

`lackluster-hack`의 터미널 배경은 Neovim의 `Normal.bg`인 `#101010`을 사용한다. Herdr의 불투명한 패널과 사이드바도 같은 배경을 사용한다. 원본 팔레트와 나머지 앱의 색은 유지한다.

Herdr의 상태색과 선택 강조는 내장 테마에 맡긴다. Rose Pine, Catppuccin Mocha와 Latte는 대응하는 내장 테마를 사용한다. Coolnight는 내장 Tokyo Night를 사용한다. 그 외에는 내장 `terminal`로 ANSI 팔레트를 따른다. 창 배경의 투명 여부만 덮어쓴다.

tmux 상태줄은 배경 블록 없이 세션 이름과 창 목록을 세로선으로 구분한다. 세션 앞에는 터미널 아이콘을 두고 확대 중인 창에는 확대 아이콘을 붙인다. 현재 창은 강조색과 굵은 글씨로 표시한다. prefix를 누르면 세션 아이콘과 이름의 색이 바뀐다. 중복되는 오른쪽 경로는 표시하지 않는다. `colorscheme/tmux.conf`를 그대로 사용하며 색상은 터미널 팔레트를 따른다.

```sh
PYTHONDONTWRITEBYTECODE=1 ~/.local/share/dotfiles-theme/venv/bin/python ~/dotfiles/colorscheme/verify.py
PYTHONDONTWRITEBYTECODE=1 ~/.local/share/dotfiles-theme/venv/bin/python ~/dotfiles/colorscheme/regression.py
```

첫 검사는 56개 조합마다 Neovim을 새로 시작해 실제 lazy.nvim 로딩, 기본 배경, 선택 영역, diff, 문법 색상과 ANSI 설정을 확인한다. shell 검사에서는 실제 앱 갱신을 끄고 전환, 같은 상태 재요청, 잘못된 이름 거부, Git diff 유지를 확인한다. 두 번째 검사는 TOML 편집, XDG 백업, 원본 갱신 뒤 캐시와 ANSI 수집, 공식 터미널 포트, 빈 문법 색상의 상속, 배경 없는 diff 처리, 설치 실패 시 중단과 tmux 팝업의 설정 전달을 확인한다. GUI 화면 검사는 별도다.

## 팔레트 관리하기

`palettes/*.json`에는 원본 이름을 유지한 전체 색상, 문법 역할, 터미널 색상과 Neovim 선택 정보가 있다. `sources.json`에는 원본 커밋과 archive 체크섬이 있다. 라이선스는 `licenses`에 있다. Zenbones의 무작위 선택기는 별도 팔레트로 세지 않는다.

원본 커밋을 갱신할 때 `sources.json`의 커밋, URL, 체크섬을 함께 갱신한 뒤 아래 명령을 실행한다. `collect`는 의도적으로 추적 중인 팔레트를 바꾼다. `build`와 일상 전환은 추적 파일을 바꾸지 않는다.

```sh
~/.local/share/dotfiles-theme/venv/bin/python ~/dotfiles/colorscheme/build.py fetch
~/.local/share/dotfiles-theme/venv/bin/python ~/dotfiles/colorscheme/build.py collect
bash ~/dotfiles/colorscheme/install.sh
theme apply
```

Herdr 공통 설정이나 변환 코드를 바꿨을 때도 생성 파일을 다시 만든다. Neovim 설정 변경은 다음 시작에서 직접 읽으므로 다시 생성하지 않아도 된다. Catppuccin integration 목록은 `nvim/lua/smallzoodev/colorscheme.lua`에 있다. 원본 수집은 사용자 ANSI와 highlight를 적용하지 않는다. `colorscheme/nvim.lua`는 원본 수집과 캐시 준비에만 사용한다.

생성 파일은 `$XDG_DATA_HOME/dotfiles-theme`에 둔다. 기본 경로는 `~/.local/share/dotfiles-theme`다. 현재 선택은 `$XDG_STATE_HOME/dotfiles-theme/current` 링크에 둔다. 기본 경로는 `~/.local/state/dotfiles-theme/current`다. XDG 환경변수가 상대경로이면 기본값을 사용한다. 위 검증과 갱신 명령은 기본 DATA 경로를 기준으로 적었다. `XDG_DATA_HOME`을 지정했다면 가상환경 경로도 그에 맞춘다.

return function(name)
  local root = vim.fn.expand("~/dotfiles/colorscheme/")
  local function read(path)
    return vim.json.decode(table.concat(vim.fn.readfile(root .. path), "\n"))
  end
  local palette = read("palettes/" .. name .. ".json")
  local sources = read("sources.json")
  local profile = palette.nvim
  local family = profile.family
  local data = vim.fn.fnamemodify(vim.fn.stdpath("data"), ":h")
  if data:sub(1, 1) ~= "/" then data = vim.env.HOME .. "/.local/share" end
  local function directory(key)
    return data .. "/dotfiles-theme/sources/" .. key .. "/" .. sources[key].commit
  end
  local options = {
    ["rose-pine"] = { variant = "main", styles = { italic = false } },
    catppuccin = {
      no_italic = true,
      term_colors = true,
      auto_integrations = false,
      integrations = {
        blink_cmp = { enabled = true }, dropbar = { enabled = true },
        flash = true, fzf = true, gitsigns = true, mason = true,
        mini = { enabled = true }, dap = true, dap_ui = true,
        snacks = true, lsp_trouble = true, which_key = true,
      },
    },
    cyberdream = { italic_comments = false, variant = "default" },
    github = { options = { styles = { comments = "NONE", keywords = "NONE" } } },
    lackluster = {},
    coolnight = {
      style = "night",
      styles = { comments = { italic = false }, keywords = { italic = false } },
      on_colors = function(colors)
        local terminal = palette.terminal
        for _, key in ipairs({ "bg", "bg_dark", "bg_float" }) do colors[key] = terminal.background end
        for _, key in ipairs({ "bg_popup", "bg_highlight", "bg_visual" }) do colors[key] = terminal.selection_background end
        colors.fg, colors.fg_dark = terminal.foreground, terminal.foreground
        for key, index in pairs({ comment = 9, red = 2, green = 3, yellow = 4, blue = 5, magenta = 6, cyan = 7 }) do
          colors[key] = terminal.ansi[index]
        end
      end,
      on_highlights = function(highlights)
        for _, highlight in pairs(highlights) do
          if type(highlight) == "table" then highlight.italic = false end
        end
      end,
    },
  }
  return {
    name = family,
    dir = directory(family),
    lazy = false,
    priority = 1000,
    dependencies = family == "zenbones" and { { name = "lush", dir = directory("lush") } } or nil,
    opts = options[family],
    config = function(_, opts)
      vim.o.background = profile.background
      if family == "zenbones" then
        vim.g[profile.scheme .. "_italic_comments"] = false
        vim.g[profile.scheme .. "_italic_strings"] = false
      else
        require(({ coolnight = "tokyonight", github = "github-theme" })[family] or family).setup(opts)
      end
      vim.cmd.colorscheme(profile.scheme)
    end,
  }, palette
end

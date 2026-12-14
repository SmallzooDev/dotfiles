local code = vim.env.DOTFILES_THEME_CODE
vim.o.loadplugins = true
vim.opt.rtp:prepend(code .. "/../nvim")
vim.opt.rtp:prepend(vim.fn.stdpath("data") .. "/lazy/lazy.nvim")
require("lazy").setup({
  spec = { dofile(code .. "/../nvim/lua/smallzoodev/plugins/colorscheme.lua") },
  lockfile = vim.fn.stdpath("state") .. "/lazy-lock.json",
  install = { missing = false },
  checker = { enabled = false },
  change_detection = { enabled = false },
  pkg = { enabled = false },
})
local selected = dofile(vim.fn.stdpath("config") .. "/theme.lua")
local name = selected.name
local palette = vim.json.decode(table.concat(vim.fn.readfile(code .. "/palettes/" .. name .. ".json"), "\n"))
local normal = vim.api.nvim_get_hl(0, { name = "Normal", link = false })
assert((normal.bg == nil) == selected.transparent, name .. ": wrong transparency")
assert(vim.g.colors_name == palette.nvim.scheme, name .. ": wrong colorscheme")
assert(vim.o.background == palette.nvim.background, name .. ": wrong background")
for _, group in ipairs({ "Visual", "DiffAdd", "DiffDelete", "@keyword.return", "@variable.parameter" }) do
  local highlight = vim.api.nvim_get_hl(0, { name = group, link = false })
  for key, color in pairs(palette.highlights[group]) do
    assert(highlight[key] == tonumber(color:sub(2), 16), name .. ": changed " .. group .. "." .. key)
  end
end
for index, color in ipairs(palette.terminal.ansi) do
  assert(vim.g["terminal_color_" .. index - 1] == color, name .. ": wrong ANSI palette")
end
local count = 0
local sources = vim.json.decode(table.concat(vim.fn.readfile(code .. "/sources.json"), "\n"))
for family in pairs(sources) do
  local plugin = require("lazy.core.config").plugins[family]
  if family ~= "lush" and plugin and plugin._.loaded then count = count + 1 end
end
assert(count == 1, name .. ": expected one loaded theme")
assert(vim.fn.isdirectory(vim.fn.fnamemodify(vim.fn.stdpath("state"), ":h") .. "/dotfiles-theme/nvim") == 0)
vim.cmd.qa()

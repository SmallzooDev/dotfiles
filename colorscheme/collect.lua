vim.opt.rtp:prepend(vim.env.DOTFILES_THEME_CODE .. "/../nvim")
local spec, data = require("smallzoodev.colorscheme")(vim.env.DOTFILES_THEME_NAME)
local profile = data.nvim
dofile(vim.env.DOTFILES_THEME_CODE .. "/nvim.lua")(spec)

local palette
if profile.family == "rose-pine" then
  palette = require("rose-pine.palette")
elseif profile.family == "coolnight" then
  palette = require("tokyonight.colors").setup({ style = "night" })
elseif profile.family == "catppuccin" then
  palette = require("catppuccin.palettes").get_palette(profile.scheme:match("catppuccin%-(.*)"))
elseif profile.family == "cyberdream" then
  palette = require("cyberdream.colors").default
elseif profile.family == "lackluster" then
  palette = { color = require("lackluster.color"), special = require("lackluster.color-special") }
elseif profile.family == "zenbones" then
  palette = require(profile.scheme .. ".palette")[profile.background]
elseif profile.family == "github" then
  palette = require("github-theme.palette").load(profile.scheme)
end

local function colors(value)
  if type(value) == "string" and value:match("^#%x%x%x%x%x%x$") then
    return value:lower()
  end
  if type(value) ~= "table" then
    return nil
  end
  if type(value.hex) == "string" then
    return value.hex:lower()
  end
  local result = vim.empty_dict()
  for key, item in pairs(value) do
    result[key] = colors(item)
  end
  return result
end

local highlights = {}
for _, group in ipairs({
  "Normal", "NormalFloat", "Visual", "CursorLine", "StatusLine", "Comment", "LineNr",
  "Function", "String", "Number", "Boolean", "Keyword", "Type", "Constant", "Identifier",
  "Statement", "Operator", "PreProc", "Special", "Delimiter", "Error", "DiagnosticError",
  "DiagnosticWarn", "DiagnosticInfo", "DiagnosticHint", "DiffAdd", "DiffDelete", "DiffChange", "DiffText",
  "@keyword.return", "@keyword.exception", "@variable.parameter", "@type.builtin", "@function.builtin", "@string.escape",
}) do
  local highlight = vim.api.nvim_get_hl(0, { name = group, link = false })
  highlights[group] = vim.empty_dict()
  for _, key in ipairs({ "fg", "bg", "sp" }) do
    if highlight[key] then
      highlights[group][key] = string.format("#%06x", highlight[key])
    end
  end
end
local terminal = {}
for index = 0, 15 do
  terminal[index + 1] = vim.g["terminal_color_" .. index]
end
vim.fn.writefile({ vim.json.encode({ palette = colors(palette), highlights = highlights, terminal = terminal }) }, vim.env.DOTFILES_THEME_OUTPUT)
vim.cmd.qa()

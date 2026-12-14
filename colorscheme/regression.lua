local code = vim.env.DOTFILES_THEME_CODE
local read = vim.fn.readfile
vim.fn.readfile = function(path, ...)
  local lines = read(path, ...)
  if path == code .. "/sources.json" then
    local sources = vim.json.decode(table.concat(lines, "\n"))
    sources.catppuccin.commit = vim.env.TEST_COMMIT
    return { vim.json.encode(sources) }
  end
  if path == code .. "/palettes/catppuccin-mocha.json" then
    local palette = vim.json.decode(table.concat(lines, "\n"))
    palette.terminal.ansi[2] = "#654321"
    return { vim.json.encode(palette) }
  end
  return lines
end
if vim.env.TEST_COLLECT == "1" then
  dofile(code .. "/collect.lua")
else
  vim.opt.rtp:prepend(code .. "/../nvim")
  local spec = require("smallzoodev.colorscheme")("catppuccin-mocha")
  dofile(code .. "/nvim.lua")(spec)
  local color = vim.api.nvim_get_hl(0, { name = "DiagnosticError", link = false }).fg
  vim.fn.writefile({ string.format("#%06x", color) }, vim.env.DOTFILES_THEME_OUTPUT)
  vim.cmd.qa()
end

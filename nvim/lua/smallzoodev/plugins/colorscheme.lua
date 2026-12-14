local selected = dofile(vim.fn.stdpath("config") .. "/theme.lua")
local spec, palette = require("smallzoodev.colorscheme")(selected.name)
local configure = spec.config
spec.config = function(plugin, opts)
  configure(plugin, opts)
  for index, color in ipairs(palette.terminal.ansi) do vim.g["terminal_color_" .. (index - 1)] = color end
  vim.api.nvim_set_hl(0, "Cursor", { fg = "bg", bg = "fg" })
  vim.api.nvim_set_hl(0, "lCursor", { link = "Cursor" })
  vim.api.nvim_set_hl(0, "DropBarMenuHoverEntry", { link = "LspReferenceText" })
  vim.api.nvim_set_hl(0, "DropBarMenuCurrentContext", { link = "Visual" })
  vim.api.nvim_set_hl(0, "DropBarMenuHoverIcon", {})
  vim.api.nvim_set_hl(0, "DropBarMenuCursor", { blend = 100, nocombine = true })
  vim.api.nvim_set_hl(0, "DropBarIconUIPickPivot", { link = "Special" })
  if selected.transparent then
    local foreground = vim.api.nvim_get_hl(0, { name = "Normal", link = false }).fg
    local groups = {
      "Normal", "NormalNC", "SignColumn", "EndOfBuffer", "NormalFloat",
      "FloatBorder", "FloatTitle", "FloatFooter", "WinSeparator",
      "WinBar", "WinBarNC", "StatusLine", "StatusLineNC", "TabLine", "TabLineFill",
      "Pmenu", "PmenuKind", "PmenuExtra", "LspInlayHint",
      "BlinkCmpMenu", "BlinkCmpMenuBorder", "BlinkCmpDoc", "BlinkCmpDocBorder",
      "BlinkCmpDocSeparator", "BlinkCmpSignatureHelp", "BlinkCmpSignatureHelpBorder",
      "FzfLuaNormal", "FzfLuaBorder", "FzfLuaTitle", "FzfLuaPreviewNormal",
      "FzfLuaPreviewBorder", "FzfLuaPreviewTitle", "FzfLuaHelpNormal", "FzfLuaHelpBorder",
      "FzfLuaFzfNormal", "FzfLuaFzfBorder", "FzfLuaFzfSeparator", "FzfLuaFzfGutter",
      "WhichKeyNormal", "WhichKeyFloat", "WhichKeyBorder", "WhichKeyTitle", "WhichKey",
      "SnacksNormal", "SnacksNormalNC", "SnacksPicker", "SnacksPickerBorder",
      "SnacksPickerInput", "SnacksPickerInputBorder", "SnacksPickerInputTitle", "SnacksPickerBoxTitle",
    }
    for _, group in ipairs(vim.fn.getcompletion("BufferLine", "highlight")) do
      if not group:match("Selected$") then groups[#groups + 1] = group end
    end
    for _, group in ipairs(groups) do
      if vim.fn.hlexists(group) == 1 then
        local highlight = vim.api.nvim_get_hl(0, { name = group, link = false })
        if highlight.bg then
          highlight.fg = highlight.fg or foreground
          highlight.bg = nil
          vim.api.nvim_set_hl(0, group, highlight)
        end
      end
    end
  end
end
return spec

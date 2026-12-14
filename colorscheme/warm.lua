local apply = dofile(vim.env.DOTFILES_THEME_CODE .. "/nvim.lua")
local data = vim.env.DOTFILES_THEME_DATA
vim.opt.rtp:prepend(vim.env.DOTFILES_THEME_CODE .. "/../nvim")
local profiles = vim.fn.glob(data .. "/profiles/*/opaque/nvim.lua", false, true)
for _, path in ipairs(profiles) do
  apply(require("smallzoodev.colorscheme")(dofile(path).name))
end
print("Prepared native Neovim themes: " .. #profiles)
vim.cmd.qa()

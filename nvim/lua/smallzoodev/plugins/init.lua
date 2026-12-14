return {
  { "nvim-lua/plenary.nvim", lazy = true },
  {
    "paulbkim-dev/vim-herdr-navigation",
    lazy = false,
    dependencies = { "christoomey/vim-tmux-navigator" },
    config = function(plugin)
      dofile(plugin.dir .. "/editor/nvim.lua")
      if not vim.env.REX_BLOCK or vim.env.HERDR_PANE_ID or vim.env.TMUX then
        return
      end
      for key, direction in pairs({ h = "left", j = "down", k = "up", l = "right" }) do
        vim.keymap.set("n", "<C-" .. key .. ">", function()
          local win = vim.api.nvim_get_current_win()
          vim.cmd("wincmd " .. key)
          if vim.api.nvim_get_current_win() == win then
            local output = vim.fn.system({ "rex", "--autostart=false", "focus", "-s", vim.env.REX_BLOCK, direction })
            if vim.v.shell_error ~= 0 then
              vim.notify(output, vim.log.levels.ERROR)
            end
          end
        end, { silent = true, desc = "Navigate " .. direction .. " (vim/rex)" })
      end
    end,
  },
}

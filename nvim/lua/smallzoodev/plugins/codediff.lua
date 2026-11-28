return {
  "esmuellert/codediff.nvim",
  cmd = "CodeDiff",
  opts = {
    keymaps = {
      view = {
        focus_explorer = false,
        toggle_explorer = false,
        stage_hunk = "<leader>dS",
        unstage_hunk = "<leader>du",
        discard_hunk = "<leader>dr",
      },
    },
  },
  keys = {
    { "<leader>dd", "<cmd>CodeDiff<cr>", desc = "Diff repository" },
    {
      "<leader>do",
      function()
        local panel = require("codediff.ui.lifecycle").get_panel(vim.api.nvim_get_current_tabpage())
        if not panel or panel.name ~= "explorer" or not panel.view then return end
        local explorer = panel.view
        require("codediff.ui.explorer").toggle_visibility(explorer)
        if not explorer.is_hidden then
          vim.api.nvim_set_current_win(explorer.split.winid)
        end
      end,
      desc = "Toggle diff explorer",
    },
    { "<leader>df", "<cmd>CodeDiff file HEAD<cr>", desc = "Diff current file" },
    { "<leader>ds", "<cmd>CodeDiff --staged<cr>", desc = "Diff staged changes" },
    { "<leader>dh", "<cmd>CodeDiff history %<cr>", desc = "Diff file history" },
    { "<leader>dH", "<cmd>CodeDiff history<cr>", desc = "Diff repository history" },
    { "<leader>db", ":CodeDiff ", desc = "Diff against revision" },
  },
}

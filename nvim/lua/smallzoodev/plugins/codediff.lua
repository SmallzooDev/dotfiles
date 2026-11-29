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
      conflict = {
        accept_current = "po",
        accept_incoming = "pt",
        accept_both = "pb",
        discard = "px",
        accept_all_current = "pO",
        accept_all_incoming = "pT",
        accept_all_both = "pB",
        discard_all = "pX",
        next_conflict = "<Tab>",
        prev_conflict = "<S-Tab>",
      },
    },
  },
  config = function(_, opts)
    require("codediff").setup(opts)
    local lifecycle = require("codediff.ui.lifecycle")
    local group = vim.api.nvim_create_augroup("SmallzooCodeDiffTitles", { clear = true })
    local pending, requests = {}, {}

    local function update_titles(tab)
      local session = lifecycle.get_session(tab)
      if not session or not session.merge or not session.result_win or not session.git_root then return end
      local request = {}
      requests[tab] = request

      local function apply(ours, info)
        if not info or requests[tab] ~= request or lifecycle.get_session(tab) ~= session or not session.merge then
          return
        end
        local ours_left = require("codediff.config").options.diff.conflict_ours_position == "left"
        local win = ours == ours_left and session.original_win or session.modified_win
        if win and vim.api.nvim_win_is_valid(win) then
          local title = ours and " Ours (Current)" or " Theirs (Incoming)"
          vim.wo[win].winbar = title .. "  " .. info:gsub("%%", "%%%%")
        end
      end

      local function describe(ref, callback)
        vim.system(
          {
            "git",
            "-C",
            session.git_root,
            "log",
            "-1",
            "--format=%h%n%D",
            "--decorate=short",
            "--decorate-refs=refs/heads/*",
            ref,
            "--",
          },
          { text = true },
          vim.schedule_wrap(function(result)
            if result.code ~= 0 then
              callback(nil)
              return
            end
            local lines = vim.split(vim.trim(result.stdout), "\n", { plain = true })
            local name = lines[2] and lines[2] ~= "" and lines[2] or ref
            callback(name .. "  " .. lines[1])
          end)
        )
      end

      describe("HEAD", function(info) apply(true, info) end)
      describe("REBASE_HEAD", function(info)
        if info then
          apply(false, "replay " .. info)
        else
          describe("MERGE_HEAD", function(merge_info) apply(false, merge_info) end)
        end
      end)
    end

    local function schedule(tab)
      if pending[tab] then return end
      pending[tab] = true
      vim.schedule(function()
        pending[tab] = nil
        update_titles(tab)
      end)
    end

    vim.api.nvim_create_autocmd("User", {
      group = group,
      pattern = "CodeDiffOpen",
      callback = function(event) schedule(event.data.tabpage) end,
    })
    vim.api.nvim_create_autocmd("OptionSet", {
      group = group,
      pattern = "winbar",
      callback = function()
        if vim.v.option_new ~= " Ours (Current)" and vim.v.option_new ~= " Theirs (Incoming)" then return end
        for _, tab in ipairs(vim.api.nvim_list_tabpages()) do
          schedule(tab)
        end
      end,
    })
    vim.api.nvim_create_autocmd("User", {
      group = group,
      pattern = "CodeDiffClose",
      callback = function(event) requests[event.data.tabpage] = nil end,
    })
  end,
  keys = {
    { "<leader>dd", "<cmd>CodeDiff<cr>", desc = "Diff repository" },
    {
      "<leader>dmm",
      function() vim.cmd.CodeDiff({ args = { "merge", vim.api.nvim_buf_get_name(0) } }) end,
      desc = "Merge current file",
    },
    {
      "<leader>dmr",
      function()
        local session = require("codediff.ui.lifecycle").get_session(vim.api.nvim_get_current_tabpage())
        if session and session.result_win and vim.api.nvim_win_is_valid(session.result_win) then
          vim.api.nvim_set_current_win(session.result_win)
        end
      end,
      desc = "Focus merge result",
    },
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

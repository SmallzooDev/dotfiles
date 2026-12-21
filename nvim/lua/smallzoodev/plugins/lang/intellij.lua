return {
  "JetBrains/intellij-lsp.nvim",
  dependencies = { "mfussenegger/nvim-dap" },
  opts = {
    keymaps = false,
    references = false,
    single_key_select = false,
    on_attach = function(_, bufnr)
      -- TODO: 추후 <leader>l 하위로 리맵
      local function map(key, rhs, desc)
        vim.keymap.set("n", "<leader>i" .. key, rhs, { buffer = bufnr, silent = true, desc = desc })
      end

      map("rr", "<cmd>IntellijLspRun<cr>", "Run main")
      map("rd", function() require("intellij-lsp.run").run_at_cursor(false) end, "Debug main")
      map("rt", "<cmd>IntellijLspTest<cr>", "Run test")
      map("dt", "<cmd>IntellijLspTestDebug<cr>", "Debug test")
      map("rT", "<cmd>IntellijLspTestLast<cr>", "Rerun last test")
      map("R", "<cmd>IntellijLspReload<cr>", "Reload IntelliJ workspace")
      map("o", "<cmd>IntellijLspOutput<cr>", "Show IntelliJ output")
    end,
  },
}

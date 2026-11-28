return {
  "Bekaboo/dropbar.nvim",
  lazy = false,
  opts = function()
    local enable = require("dropbar.configs").opts.bar.enable
    local default_sources = require("dropbar.configs").opts.bar.sources
    return {
      bar = {
        update_events = { win = { "CursorMoved", "WinResized", "BufEnter", "WinEnter" } },
        enable = function(buf, win, info)
          if not enable(buf, win, info) then
            return false
          end
          local path = vim.api.nvim_buf_get_name(buf)
          if path:match("^/tmp/zsh[^/]+%.zsh$") or path:match("^/private/tmp/zsh[^/]+%.zsh$") then
            return false
          end
          if vim.bo[buf].filetype == "markdown" then
            local home = vim.env.HOME
            if
              not vim.startswith(path, home .. "/private_vault/") and not vim.startswith(path, home .. "/public_vault/")
            then
              return false
            end
          end
          return true
        end,
        sources = function(buf, win)
          local ft = vim.bo[buf].filetype
          if
            ft == "markdown"
            or vim.bo[buf].buftype ~= ""
            or #vim.lsp.get_configs({ enabled = true, filetype = ft }) == 0
          then
            return default_sources(buf, win)
          end
          local sources = require("dropbar.sources")
          local source = {}
          local spinning = false
          local started
          local spinner = require("dropbar.bar").dropbar_symbol_t:new({
            icon_hl = "Comment",
            name_hl = "Comment",
            on_click = false,
          })
          local function animate()
            local bar = require("dropbar.utils").bar.get({ buf = buf, win = win })
            if
              not bar
              or bar.sources[1] ~= source
              or not vim.api.nvim_win_is_valid(win)
              or vim.api.nvim_win_get_buf(win) ~= buf
              or vim.api.nvim_win_get_tabpage(win) ~= vim.api.nvim_get_current_tabpage()
              or vim.b[buf].dropbar_lsp_ready
            then
              spinning = false
              started = nil
              return
            end
            started = started or vim.uv.now()
            local dots = math.floor((vim.uv.now() - started) / 250) % 3 + 1
            spinner.icon = require("snacks.util").spinner() .. " "
            spinner.name = "Loading symbols" .. string.rep(".", dots) .. string.rep(" ", 3 - dots)
            bar:redraw()
            vim.defer_fn(animate, 80)
          end
          source.get_symbols = function(source_buf, source_win, cursor)
            local symbols = sources.lsp.get_symbols(source_buf, source_win, cursor)
            if not vim.b[source_buf].dropbar_lsp_ready then
              if not spinning then
                spinning = true
                vim.defer_fn(animate, 150)
              end
              return { spinner }
            end
            return vim.list_extend(sources.path.get_symbols(source_buf, source_win, cursor), symbols)
          end
          return { source }
        end,
      },
      menu = { win_configs = { border = "none" } },
      sources = { path = { preview = false } },
    }
  end,
  config = function(_, opts)
    local guicursor
    vim.api.nvim_create_autocmd({ "BufEnter", "WinEnter" }, {
      group = vim.api.nvim_create_augroup("DropbarCursor", { clear = true }),
      callback = function()
        if vim.bo.filetype == "dropbar_menu" then
          guicursor = guicursor or vim.o.guicursor
          vim.o.guicursor = guicursor .. ",a:DropBarMenuCursor"
          local win = vim.api.nvim_get_current_win()
          vim.schedule(function()
            if vim.api.nvim_win_is_valid(win) then
              vim.api.nvim_win_call(
                win,
                function()
                  vim.opt_local.winhl:append({ MiniIndentscopeSymbol = "Special", MiniIndentscopeSymbolOff = "Special" })
                end
              )
            end
          end)
        elseif guicursor then
          vim.o.guicursor = guicursor
          guicursor = nil
        end
      end,
    })
    vim.api.nvim_create_autocmd("LspRequest", {
      group = vim.api.nvim_create_augroup("DropbarReady", { clear = true }),
      callback = function(ev)
        local request = ev.data.request
        if request.method ~= "textDocument/documentSymbol" or request.type ~= "complete" then
          return
        end
        vim.schedule(function()
          if vim.api.nvim_buf_is_valid(ev.buf) then
            vim.b[ev.buf].dropbar_lsp_ready = true
            require("dropbar.utils").bar.exec("update", { buf = ev.buf })
          end
        end)
      end,
    })
    require("dropbar").setup(opts)
  end,
  keys = {
    { "<leader>e", function() require("dropbar.api").pick() end, desc = "Pick symbols in winbar" },
  },
}

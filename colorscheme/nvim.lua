return function(spec)
  for _, dependency in ipairs(spec.dependencies or {}) do
    vim.opt.rtp:prepend(dependency.dir)
  end
  vim.opt.rtp:prepend(spec.dir)
  vim.g.colors_name = nil
  vim.cmd.highlight("clear")
  spec.config(spec, spec.opts)
end

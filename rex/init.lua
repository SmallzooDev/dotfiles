rex.bind("cmd+p", "client.palette.toggle")
rex.bind("cmd+l", "pane.go_to")

rex.bind("ctrl+f>shift+s", "client.settings")
rex.bind("ctrl+f>r", "client.config.reload")
rex.bind("ctrl+f>p", "client.tab.previous")
rex.bind("ctrl+f>n", "client.tab.next")
rex.bind("ctrl+f>enter", "pane.copy_mode.enter")
rex.bind("alt+v", "pane.copy_mode.enter")
rex.bind("ctrl+f>v", "pane.split", { direction = "right" })
rex.bind("ctrl+f>s", "pane.split", { direction = "down" })
rex.bind("ctrl+f>m", "pane.zoom")
rex.bind("ctrl+f>h", "pane.resize", { direction = "left" })
rex.bind("ctrl+f>j", "pane.resize", { direction = "down" })
rex.bind("ctrl+f>k", "pane.resize", { direction = "up" })
rex.bind("ctrl+f>l", "pane.resize", { direction = "right" })
rex.bind("ctrl+f>ctrl+f", "pane.send_key", { key = "ctrl+f" })

for key, direction in pairs({ h = "left", j = "down", k = "up", l = "right" }) do
  rex.bind("ctrl+" .. key, function()
    local process = rex.block.call("com.superlogical.terminal", "process", {})
    local name = process and process.foreground and process.foreground.name
    if not name or name == "nvim" or name == "tmux" or name == "herdr" then
      return false
    end
    return rex.session.focus_direction({ direction = direction, wrap = false }) ~= nil
  end)
end

rex.mode("resize", { exclusive = true })
rex.bind("ctrl+f>shift+r", "client.mode.enter", { name = "resize" })
rex.bind("resize/h", "pane.resize", { direction = "left" })
rex.bind("resize/j", "pane.resize", { direction = "down" })
rex.bind("resize/k", "pane.resize", { direction = "up" })
rex.bind("resize/l", "pane.resize", { direction = "right" })
rex.bind("resize/enter", "client.mode.exit")

rex.action({
  name = "apply_appearance",
  title = "Apply Dotfiles Appearance",
  run = function()
    rex.client.queue("client.setting.terminal.typography.font", { value = "JetBrainsMono Nerd Font Mono" })
    rex.client.queue("client.setting.terminal.typography.size", { value = 12 })
    rex.client.queue("client.setting.terminal.typography.style", { value = "Regular" })
    rex.client.queue("client.setting.terminal.advanced_fonts.fallback_fonts", {
      value = "Noto Sans Mono CJK KR",
    })
    rex.client.queue("client.setting.terminal.keyboard.option", { value = "sends_alt" })
    rex.client.queue("client.setting.terminal.selection.copy_on_select", { value = true })
    rex.client.queue("client.setting.interface.appearance.style", { value = "glass" })
    rex.client.queue("client.setting.interface.appearance.tint", { value = true })
    rex.client.queue("client.setting.interface.toolbar.layout", { value = "left" })
    rex.client.queue("client.setting.interface.toolbar.auto_hide_toolbar", { value = "hidden" })
    rex.client.queue("client.setting.interface.panes.density", { value = "compact" })
    rex.client.queue("client.setting.interface.panes.headers", { value = "hidden" })
    rex.client.queue("client.setting.interface.inactive_panes.content_opacity", { value = 100 })
    rex.client.queue("client.setting.interface.inactive_panes.surface_opacity", { value = 100 })
    rex.client.queue("client.setting.notifications.activity.tab_activity", { value = true })
    rex.client.queue("client.setting.notifications.activity.idle_in_activity", { value = true })
    rex.client.queue("client.sidebar.activity.by_priority", {})
  end,
})

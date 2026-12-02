return {
	{
		"folke/snacks.nvim",
		lazy = false,
		opts = {
			indent = {
				enable = true,
			},
			picker = {
				enabled = true,
			},
			zen = {
				enabled = true,
			},
		},
		keys = {
			{
				"<leader>sz",
				function()
					require("snacks").zen.zoom()
				end,
				desc = "Toggle split zoom",
			},
		},
	},
}

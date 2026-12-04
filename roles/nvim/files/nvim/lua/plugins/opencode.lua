local opencode_cmd = "/usr/local/bin/opencode"
local snacks_terminal_opts = {
	win = {
		position = "right",
		enter = false,
	},
}

return {
	"nickjvandyke/opencode.nvim",
	branch = "main",
	event = "VeryLazy",
	dependencies = {
		"folke/snacks.nvim",
	},
	init = function()
		vim.g.opencode_opts = {
			server = {
				start = function()
					require("snacks.terminal").open(opencode_cmd, snacks_terminal_opts)
				end,
			},
		}
	end,
	keys = {
		{
			"<leader>oa",
			function()
				require("opencode").ask("@this: ")
			end,
			mode = { "n", "x" },
			desc = "Ask OpenCode",
		},
		{
			"<leader>os",
			function()
				require("opencode").select()
			end,
			mode = { "n", "x" },
			desc = "Select OpenCode action",
		},
		{
			"<leader>ot",
			function()
				require("snacks.terminal").toggle(opencode_cmd, snacks_terminal_opts)
			end,
			mode = "n",
			desc = "Toggle OpenCode terminal",
		},
		{
			"<leader>oo",
			function()
				return require("opencode").operator("@this")
			end,
			mode = { "n", "x" },
			expr = true,
			desc = "Send range to OpenCode",
		},
		{
			"<leader>ol",
			function()
				return require("opencode").operator("@this") .. "_"
			end,
			mode = "n",
			expr = true,
			desc = "Send line to OpenCode",
		},
	},
}

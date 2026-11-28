return {
	"nvim-mini/mini.diff",
	event = { "BufReadPre", "BufNewFile" },
	opts = {},
	keys = {
		{
			"<leader>gd",
			function()
				require("mini.diff").toggle_overlay(0)
			end,
			desc = "Toggle Git diff overlay",
		},
	},
}

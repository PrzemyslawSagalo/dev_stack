local M = {
	"rcarriga/nvim-dap-ui",
	dependencies = {
		"nvim-neotest/nvim-nio",
		"mfussenegger/nvim-dap",
		"mfussenegger/nvim-dap-python",
		"jay-babu/mason-nvim-dap.nvim",
	},
}

function M.get_float_dimensions(columns, lines)
	return {
		width = math.floor(columns * 0.9),
		height = math.floor(lines * 0.9),
	}
end

function M.get_python_adapter()
	local mason_python = vim.fn.stdpath("data") .. "/mason/packages/debugpy/venv/bin/python"
	if vim.fn.executable(mason_python) == 1 then
		return mason_python
	end
	return "python3"
end

function M.config()
	local dap = require("dap")
	local dapui = require("dapui")
	local dap_python = require("dap-python")

	require("mason-nvim-dap").setup({
		ensure_installed = { "python", "kotlin", "codelldb" },
		automatic_installation = true,
		handlers = {},
	})

	dap_python.setup(M.get_python_adapter())

	local keymap = vim.keymap.set

	keymap("n", "<leader>dc", dap.continue, { desc = "Debug: Continue", silent = true })
	keymap("n", "<leader>do", dap.step_over, { desc = "Debug: Step Over", silent = true })
	keymap("n", "<leader>di", dap.step_into, { desc = "Debug: Step Into", silent = true })
	keymap("n", "<leader>du", dap.step_out, { desc = "Debug: Step Out", silent = true })
	keymap("n", "<leader>db", dap.toggle_breakpoint, { desc = "Debug: Toggle Breakpoint", silent = true })
	keymap("n", "<leader>dt", dap.terminate, { desc = "Debug: Terminate", silent = true })
	keymap("n", "<leader>dk", function()
		dap.set_breakpoint(vim.fn.input("Breakpoint condition: "))
	end, { desc = "Debug: Conditional Breakpoint", silent = true })
	keymap("n", "<leader>dr", dap.clear_breakpoints, { desc = "Debug: Clear Breakpoints", silent = true })
	keymap("n", "<leader>dm", dapui.toggle, { desc = "Debug: Toggle UI", silent = true })
	keymap("n", "<leader>dx", dap_python.test_method, { desc = "Debug: Test Method", silent = true })

	keymap("n", "<leader>df", function()
		local dims = M.get_float_dimensions(vim.o.columns, vim.o.lines)
		dapui.float_element(nil, { width = dims.width, height = dims.height, enter = true, position = "center" })
	end, { desc = "Debug: Float Element", silent = true })

	keymap({ "n", "x" }, "<leader>de", function()
		local mode = vim.fn.mode()
		local expr
		if mode == "v" or mode == "V" or mode == "\22" then
			expr = table.concat(vim.fn.getregion(vim.fn.getpos("v"), vim.fn.getpos("."), { type = mode }), "\n")
			vim.api.nvim_feedkeys(vim.api.nvim_replace_termcodes("<Esc>", true, false, true), "n", false)
		else
			expr = vim.fn.expand("<cexpr>")
		end
		if expr and expr ~= "" then
			dapui.open()
			require("dap.repl").execute(expr)
		end
	end, { desc = "Debug: Send to REPL", silent = true })

	dapui.setup({
		controls = {
			element = "repl",
			enabled = true,
		},
		element_mappings = {},
		expand_lines = true,
		floating = { border = "single", mappings = { close = { "q", "<Esc>" } } },
		force_buffers = true,
		icons = { collapsed = "", current_frame = "", expanded = "" },
		layouts = {
			{ elements = { { id = "repl", size = 1 } }, position = "bottom", size = 15 },
		},
		mappings = {
			edit = "e",
			expand = { "<CR>", "<2-LeftMouse>" },
			open = "o",
			remove = "d",
			repl = "r",
			toggle = "t",
		},
		render = { indent = 1, max_value_lines = 100 },
	})

	dap.listeners.on_config["autosave"] = function(config)
		vim.cmd("wall")
		return config
	end

	dap.listeners.after.event_initialized["dapui_config"] = function()
		dapui.open()
	end
end

return M

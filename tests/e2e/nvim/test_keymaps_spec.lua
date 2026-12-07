-- luacheck: std +busted

describe("safe buffer close keymap (:Bdelete via vim-bbye)", function()
	after_each(function()
		vim.cmd("silent! only!")
	end)

	it("given normal mode, when inspecting the <leader>q mapping, then it maps to :Bdelete<CR>", function()
		local map_info = vim.fn.maparg("<leader>q", "n", false, true)
		assert.is_not_nil(map_info)
		assert.are.same(":Bdelete<CR>", map_info.rhs)
	end)

	it(
		"given two buffers in a vertical split, when executing :Bdelete, then layout is kept and buffer is unlisted",
		function()
			local buf1 = vim.api.nvim_create_buf(true, false)
			local buf2 = vim.api.nvim_create_buf(true, false)
			assert.is_true(vim.api.nvim_buf_is_valid(buf1))
			assert.is_true(vim.api.nvim_buf_is_valid(buf2))

			local win1 = vim.api.nvim_get_current_win()
			vim.api.nvim_win_set_buf(win1, buf1)
			vim.cmd("vsplit")
			local win2 = vim.api.nvim_get_current_win()
			vim.api.nvim_win_set_buf(win2, buf2)
			assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))

			vim.api.nvim_set_current_win(win1)
			assert.are.same(buf1, vim.api.nvim_get_current_buf())

			vim.cmd("Bdelete")

			assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))
			assert.is_false(vim.api.nvim_buf_is_loaded(buf1))
			assert.are.same(0, vim.fn.buflisted(buf1))

			vim.cmd("silent! only!")
			pcall(vim.api.nvim_buf_delete, buf1, { force = true })
			pcall(vim.api.nvim_buf_delete, buf2, { force = true })
		end
	)

	it("given two buffers in a vertical split, when executing native :bdelete, then the split window closes", function()
		local cbuf1 = vim.api.nvim_create_buf(true, false)
		local cbuf2 = vim.api.nvim_create_buf(true, false)
		local cwin1 = vim.api.nvim_get_current_win()
		vim.api.nvim_win_set_buf(cwin1, cbuf1)
		vim.cmd("vsplit")
		local cwin2 = vim.api.nvim_get_current_win()
		vim.api.nvim_win_set_buf(cwin2, cbuf2)
		assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))

		vim.api.nvim_set_current_win(cwin1)
		vim.cmd("bdelete")

		assert.are.same(1, #vim.api.nvim_tabpage_list_wins(0))
		pcall(vim.api.nvim_buf_delete, cbuf1, { force = true })
		pcall(vim.api.nvim_buf_delete, cbuf2, { force = true })
	end)
end)

describe("copilot keymaps and collision protection", function()
	before_each(function()
		vim.api.nvim_exec_autocmds("InsertEnter", {})
	end)

	it(
		"given InsertEnter fired, when inspecting insert mode mappings, then Copilot Meta shortcuts are registered",
		function()
			local map_accept = vim.fn.maparg("<M-\\>", "i", false, true)
			assert.is_not_nil(map_accept)
			assert.are.same(1, map_accept.expr)
			assert.matches("copilot#Accept", map_accept.rhs, 1, true)

			local map_next = vim.fn.maparg("<M-]>", "i", false, true)
			assert.is_not_nil(map_next)
			assert.are.same("<Plug>(copilot-next)", map_next.rhs)

			local map_prev = vim.fn.maparg("<M-[>", "i", false, true)
			assert.is_not_nil(map_prev)
			assert.are.same("<Plug>(copilot-previous)", map_prev.rhs)

			local map_dismiss = vim.fn.maparg("<M-w>", "i", false, true)
			assert.is_not_nil(map_dismiss)
			assert.are.same("<Plug>(copilot-dismiss)", map_dismiss.rhs)
		end
	)

	it(
		"given InsertEnter fired, when inspecting <C-c>, <C-j>, and <C-k>, then they are not hijacked by Copilot",
		function()
			local protected_keys = { "<C-c>", "<C-j>", "<C-k>" }
			for _, key in ipairs(protected_keys) do
				local map_info = vim.fn.maparg(key, "i", false, true)
				local rhs = map_info and map_info.rhs or ""
				local desc = map_info and map_info.desc or ""
				assert.has_no.match("copilot", rhs, 1, true, "Key " .. key .. " is mapped to Copilot rhs: " .. rhs)
				assert.falsy(string.find(desc, "Copilot", 1, true), "Key " .. key .. " has Copilot desc: " .. desc)
			end
		end
	)
end)

describe("dap runtime keymaps & lifecycle (zero-mock real plugins)", function()
	after_each(function()
		require("dapui").close()
		vim.cmd("silent! only!")
	end)

	it(
		"given Neovim with DAP loaded, when inspecting normal mode mappings, then all DAP keymaps are registered",
		function()
			local dap = require("dap")
			local dapui = require("dapui")
			local dap_python = require("dap-python")

			local direct_mappings = {
				{ lhs = "<leader>dc", expected_fn = dap.continue, desc = "Debug: Continue" },
				{ lhs = "<leader>do", expected_fn = dap.step_over, desc = "Debug: Step Over" },
				{ lhs = "<leader>di", expected_fn = dap.step_into, desc = "Debug: Step Into" },
				{ lhs = "<leader>du", expected_fn = dap.step_out, desc = "Debug: Step Out" },
				{ lhs = "<leader>db", expected_fn = dap.toggle_breakpoint, desc = "Debug: Toggle Breakpoint" },
				{ lhs = "<leader>dt", expected_fn = dap.terminate, desc = "Debug: Terminate" },
				{ lhs = "<leader>dr", expected_fn = dap.clear_breakpoints, desc = "Debug: Clear Breakpoints" },
				{ lhs = "<leader>dm", expected_fn = dapui.toggle, desc = "Debug: Toggle UI" },
				{ lhs = "<leader>dx", expected_fn = dap_python.test_method, desc = "Debug: Test Method" },
			}

			for _, mapping in ipairs(direct_mappings) do
				local map_info = vim.fn.maparg(mapping.lhs, "n", false, true)
				assert.is_not_nil(map_info, "Mapping not found for " .. mapping.lhs)
				assert.are.equal(
					mapping.expected_fn,
					map_info.callback,
					"Expected direct function reference equality for " .. mapping.lhs
				)
				assert.are.equal(mapping.desc, map_info.desc, "Expected matching desc for " .. mapping.lhs)
			end

			local closure_mappings = {
				{ lhs = "<leader>dk", desc = "Debug: Conditional Breakpoint" },
				{ lhs = "<leader>df", desc = "Debug: Float Element" },
			}

			for _, mapping in ipairs(closure_mappings) do
				local map_info = vim.fn.maparg(mapping.lhs, "n", false, true)
				assert.is_not_nil(map_info, "Mapping not found for " .. mapping.lhs)
				assert.are.equal("function", type(map_info.callback), "Expected callback function for " .. mapping.lhs)
				assert.are.equal(mapping.desc, map_info.desc, "Expected matching desc for " .. mapping.lhs)
			end
		end
	)

	it(
		"given a single-window layout with DAP listeners, when event_initialized fires, then dapui opens additional windows",
		function()
			local dap = require("dap")
			assert.are.same(1, #vim.api.nvim_tabpage_list_wins(0))

			dap.listeners.after.event_initialized["dapui_config"]()

			assert.is_true(#vim.api.nvim_tabpage_list_wins(0) > 1)
		end
	)

	it("given open dapui, when inspecting event_terminated, then dapui_config is nil and layout stays open", function()
		local dap = require("dap")
		require("dapui").open()
		assert.is_true(#vim.api.nvim_tabpage_list_wins(0) > 1)
		assert.is_nil(dap.listeners.before.event_terminated["dapui_config"])
		assert.is_true(#vim.api.nvim_tabpage_list_wins(0) > 1)
	end)

	it("given open dapui, when inspecting event_exited, then dapui_config is nil and layout stays open", function()
		local dap = require("dap")
		require("dapui").open()
		assert.is_true(#vim.api.nvim_tabpage_list_wins(0) > 1)
		assert.is_nil(dap.listeners.before.event_exited["dapui_config"])
		assert.is_true(#vim.api.nvim_tabpage_list_wins(0) > 1)
	end)

	it("given a 100x50 screen, when calculating float dimensions, then they are 90% of the screen", function()
		local dap = require("plugins.dap")
		assert.are.same({ width = 90, height = 45 }, dap.get_float_dimensions(100, 50))
	end)

	it("given a 105x53 screen, when calculating float dimensions, then odd 90% dimensions are floored", function()
		local dap = require("plugins.dap")
		assert.are.same({ width = 94, height = 47 }, dap.get_float_dimensions(105, 53))
	end)

	it("given a 10x10 screen, when calculating float dimensions, then they are 90% of the screen", function()
		local dap = require("plugins.dap")
		assert.are.same({ width = 9, height = 9 }, dap.get_float_dimensions(10, 10))
	end)
end)

describe("dap autosave on_config hook", function()
	local tracked_bufs = {}
	local tracked_files = {}

	after_each(function()
		for _, buf in ipairs(tracked_bufs) do
			if vim.api.nvim_buf_is_valid(buf) then
				vim.api.nvim_buf_delete(buf, { force = true })
			end
		end
		tracked_bufs = {}
		for _, path in ipairs(tracked_files) do
			vim.fs.rm(path, { force = true })
		end
		tracked_files = {}
	end)

	it(
		"given a modified named buffer, when dap on_config listeners run, "
			.. "then the file is saved on disk and config is returned",
		function()
			local tmpfile = vim.fn.tempname() .. ".txt"
			table.insert(tracked_files, tmpfile)
			vim.fn.writefile({ "initial" }, tmpfile)

			vim.cmd("edit " .. vim.fn.fnameescape(tmpfile))
			local buf = vim.api.nvim_get_current_buf()
			table.insert(tracked_bufs, buf)
			vim.api.nvim_buf_set_lines(buf, 0, -1, false, { "updated" })
			assert.is_true(vim.bo[buf].modified)

			local cfg = { type = "python", request = "launch", name = "test" }
			local returned = require("dap").listeners.on_config["autosave"](cfg)

			assert.are.equal(cfg, returned)
			assert.is_false(vim.bo[buf].modified)
			assert.are.same({ "updated" }, vim.fn.readfile(tmpfile))
		end
	)

	it(
		"given a modified background buffer while another buffer is focused, "
			.. "when dap on_config listeners run, then the background buffer is saved on disk",
		function()
			local bg_file = vim.fn.tempname() .. ".txt"
			local fg_file = vim.fn.tempname() .. ".txt"
			table.insert(tracked_files, bg_file)
			table.insert(tracked_files, fg_file)
			vim.fn.writefile({ "bg initial" }, bg_file)
			vim.fn.writefile({ "fg initial" }, fg_file)

			vim.cmd("edit " .. vim.fn.fnameescape(bg_file))
			local bg_buf = vim.api.nvim_get_current_buf()
			table.insert(tracked_bufs, bg_buf)
			vim.api.nvim_buf_set_lines(bg_buf, 0, -1, false, { "bg updated" })

			vim.cmd("edit " .. vim.fn.fnameescape(fg_file))
			local fg_buf = vim.api.nvim_get_current_buf()
			table.insert(tracked_bufs, fg_buf)
			assert.are.equal(fg_buf, vim.api.nvim_get_current_buf())

			require("dap").listeners.on_config["autosave"]({ type = "python", request = "launch", name = "test" })

			assert.is_false(vim.bo[bg_buf].modified)
			assert.are.same({ "bg updated" }, vim.fn.readfile(bg_file))
		end
	)
end)

describe("mini.diff keymap", function()
	it("given normal mode, when inspecting the <leader>gd mapping, then it registers toggle overlay", function()
		local map_info = vim.fn.maparg("<leader>gd", "n", false, true)
		assert.is_not_nil(map_info)
		assert.are.equal("function", type(map_info.callback))
		assert.are.equal("Toggle Git diff overlay", map_info.desc)
	end)
end)

describe("opencode.nvim keymaps and snacks integration", function()
	it("given Neovim config loaded, when requiring opencode, then public API functions exist", function()
		local opencode = require("opencode")
		assert.are.equal("function", type(opencode.ask))
		assert.are.equal("function", type(opencode.select))
		assert.are.equal("function", type(opencode.operator))
	end)

	it("given snacks.nvim configured, when inspecting input and terminal opts, then both are enabled", function()
		local snacks = require("snacks")
		assert.is_true(snacks.config.get("input", {}).enabled)
		assert.is_true(snacks.config.get("terminal", {}).enabled)
	end)

	it("given normal mode, when inspecting <leader>o* mappings, then OpenCode keymaps are registered", function()
		local expected = {
			{ lhs = "<leader>oa", desc = "Ask OpenCode", expr = 0 },
			{ lhs = "<leader>os", desc = "Select OpenCode action", expr = 0 },
			{ lhs = "<leader>ot", desc = "Toggle OpenCode terminal", expr = 0 },
			{ lhs = "<leader>oo", desc = "Send range to OpenCode", expr = 1 },
			{ lhs = "<leader>ol", desc = "Send line to OpenCode", expr = 1 },
		}

		for _, mapping in ipairs(expected) do
			local map_info = vim.fn.maparg(mapping.lhs, "n", false, true)
			assert.is_not_nil(map_info, "Mapping not found for " .. mapping.lhs)
			assert.are.equal("function", type(map_info.callback), "Expected callback for " .. mapping.lhs)
			assert.are.equal(mapping.desc, map_info.desc, "Expected desc for " .. mapping.lhs)
			assert.are.same(mapping.expr, map_info.expr, "Expected expr flag for " .. mapping.lhs)
		end
	end)

	it("given visual mode, when inspecting <leader>o* mappings, then OpenCode range keymaps are registered", function()
		local expected = {
			{ lhs = "<leader>oa", desc = "Ask OpenCode" },
			{ lhs = "<leader>os", desc = "Select OpenCode action" },
			{ lhs = "<leader>oo", desc = "Send range to OpenCode" },
		}

		for _, mapping in ipairs(expected) do
			local map_info = vim.fn.maparg(mapping.lhs, "x", false, true)
			assert.is_not_nil(map_info, "Visual mapping not found for " .. mapping.lhs)
			assert.are.equal("function", type(map_info.callback), "Expected callback for " .. mapping.lhs)
			assert.are.equal(mapping.desc, map_info.desc, "Expected desc for " .. mapping.lhs)
		end
	end)
end)

describe("direnv.vim plugin", function()
	it(
		"given .envrc loading .env and .env-dev, when DirenvExport runs, then .env-dev overrides .env in vim.env",
		function()
			local tmpdir = vim.fn.tempname()
			vim.fn.mkdir(tmpdir, "p")
			local orig_cwd = vim.fn.getcwd()

			local ok, err = pcall(function()
				vim.fn.writefile({ "DIRENV_E2E_BASE=base_only", "DIRENV_E2E_SHARED=from_env" }, tmpdir .. "/.env")
				vim.fn.writefile({ "DIRENV_E2E_DEV=dev_only", "DIRENV_E2E_SHARED=from_env_dev" }, tmpdir .. "/.env-dev")
				vim.fn.writefile({ "dotenv .env", "dotenv .env-dev" }, tmpdir .. "/.envrc")

				local allow = vim.system({ "direnv", "allow", tmpdir }):wait()
				assert.are.same(0, allow.code)

				vim.cmd("cd " .. vim.fn.fnameescape(tmpdir))
				vim.cmd("DirenvExport")

				vim.wait(3000, function()
					return vim.env.DIRENV_E2E_DEV == "dev_only"
				end)

				assert.are.same("base_only", vim.env.DIRENV_E2E_BASE)
				assert.are.same("dev_only", vim.env.DIRENV_E2E_DEV)
				assert.are.same("from_env_dev", vim.env.DIRENV_E2E_SHARED)
			end)

			vim.cmd("cd " .. vim.fn.fnameescape(orig_cwd))
			vim.env.DIRENV_E2E_BASE = nil
			vim.env.DIRENV_E2E_DEV = nil
			vim.env.DIRENV_E2E_SHARED = nil
			vim.fs.rm(tmpdir, { recursive = true, force = true })

			if not ok then
				error(err, 0)
			end
		end
	)

	it(
		"given direnv_env_reload group, when listing autocmds, then BufWritePost and FocusGained are registered",
		function()
			local autocmds = vim.api.nvim_get_autocmds({ group = "direnv_env_reload" })
			local by_event = {}
			for _, ac in ipairs(autocmds) do
				by_event[ac.event] = by_event[ac.event] or {}
				by_event[ac.event][ac.pattern] = true
			end
			assert.are.same({ [".env"] = true, [".env-*"] = true, [".env.*"] = true }, by_event["BufWritePost"])
			assert.are.same({ ["*"] = true }, by_event["FocusGained"])
		end
	)
end)

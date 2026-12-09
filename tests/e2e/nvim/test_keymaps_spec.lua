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
	local tracked_bufs = {}

	local function get_dap_repl_lines()
		local repl_buf = vim.iter(vim.api.nvim_list_bufs()):find(function(b)
			return vim.bo[b].filetype == "dap-repl"
		end)
		return repl_buf and vim.api.nvim_buf_get_lines(repl_buf, 0, -1, false) or nil
	end

	local function open_scratch_buf(lines)
		local buf = vim.api.nvim_create_buf(false, true)
		table.insert(tracked_bufs, buf)
		vim.api.nvim_win_set_buf(0, buf)
		vim.api.nvim_buf_set_lines(buf, 0, -1, false, lines)
		vim.api.nvim_win_set_cursor(0, { 1, 0 })
		return buf
	end

	local function send_de(prefix)
		local keys = (prefix or "") .. (vim.g.mapleader or " ") .. "de"
		vim.api.nvim_feedkeys(vim.api.nvim_replace_termcodes(keys, true, false, true), "x", false)
	end

	local function get_cmp_source_names()
		return vim.tbl_map(function(s)
			return s.name
		end, require("cmp").get_config().sources)
	end

	after_each(function()
		require("dap.repl").clear()
		require("dapui").close()
		vim.cmd("silent! only!")
		for _, buf in ipairs(tracked_bufs) do
			if vim.api.nvim_buf_is_valid(buf) then
				vim.api.nvim_buf_delete(buf, { force = true })
			end
		end
		tracked_bufs = {}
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
				{ lhs = "<leader>de", desc = "Debug: Send to REPL" },
			}

			for _, mapping in ipairs(closure_mappings) do
				local map_info = vim.fn.maparg(mapping.lhs, "n", false, true)
				assert.is_not_nil(map_info, "Mapping not found for " .. mapping.lhs)
				assert.are.equal("function", type(map_info.callback), "Expected callback function for " .. mapping.lhs)
				assert.are.equal(mapping.desc, map_info.desc, "Expected matching desc for " .. mapping.lhs)
			end
		end
	)

	it("given Neovim with DAP loaded, when inspecting visual mode <leader>de mapping, then it is registered", function()
		local visual_de = vim.fn.maparg("<leader>de", "x", false, true)
		assert.is_false(vim.tbl_isempty(visual_de), "Visual mapping not found for <leader>de")
		assert.are.equal("function", type(visual_de.callback), "Expected callback function for visual <leader>de")
		assert.are.equal("Debug: Send to REPL", visual_de.desc)
	end)

	it(
		"given a single-window layout with DAP listeners, when event_initialized fires, "
			.. "then dapui opens only the REPL window at the bottom with height 15",
		function()
			local dap = require("dap")
			local main_win = vim.api.nvim_get_current_win()
			assert.are.same(1, #vim.api.nvim_tabpage_list_wins(0))

			dap.listeners.after.event_initialized["dapui_config"]()

			local wins = vim.api.nvim_tabpage_list_wins(0)
			assert.are.same(2, #wins)
			local repl_win = vim.iter(wins):find(function(w)
				return w ~= main_win
			end)
			assert.is_not_nil(repl_win)
			local repl_buf = vim.api.nvim_win_get_buf(repl_win)
			assert.are.same("dap-repl", vim.bo[repl_buf].filetype)
			assert.are.same(15, vim.api.nvim_win_get_height(repl_win))
			assert.is_true(vim.api.nvim_win_get_position(repl_win)[1] > vim.api.nvim_win_get_position(main_win)[1])
		end
	)

	it("given open dapui, when inspecting event_terminated, then dapui_config is nil and layout stays open", function()
		local dap = require("dap")
		require("dapui").open()
		assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))
		assert.is_nil(dap.listeners.before.event_terminated["dapui_config"])
		assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))
	end)

	it("given open dapui, when inspecting event_exited, then dapui_config is nil and layout stays open", function()
		local dap = require("dap")
		require("dapui").open()
		assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))
		assert.is_nil(dap.listeners.before.event_exited["dapui_config"])
		assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))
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

	it(
		"given a compound expression with cursor on the attribute, when pressing <leader>de in normal mode, "
			.. "then dapui opens and sends <cexpr> to DAP REPL",
		function()
			open_scratch_buf({ "obj.attr = 1" })
			vim.api.nvim_win_set_cursor(0, { 1, 4 })
			send_de()

			assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))
			local repl_lines = get_dap_repl_lines()
			assert.is_not_nil(repl_lines)
			assert.is_true(vim.tbl_contains(repl_lines, "dap> obj.attr"))
		end
	)

	it("given an empty line, when pressing <leader>de in normal mode, then dapui does not open", function()
		open_scratch_buf({ "" })
		send_de()

		assert.are.same(1, #vim.api.nvim_tabpage_list_wins(0))
	end)

	it(
		"given a sub-line charwise visual selection with brackets, when pressing <leader>de, "
			.. "then dapui opens, sends only the selected expression to DAP REPL, and returns to normal mode",
		function()
			open_scratch_buf({ "res = df[df['a'] > 0] + 1" })
			vim.api.nvim_win_set_cursor(0, { 1, 6 })
			send_de("v2f]")

			assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))
			assert.are.equal("n", vim.api.nvim_get_mode().mode)
			local repl_lines = get_dap_repl_lines()
			assert.is_not_nil(repl_lines)
			assert.is_true(vim.tbl_contains(repl_lines, "dap> df[df['a'] > 0]"))
		end
	)

	it(
		"given a two-line visual-line selection, when pressing <leader>de, "
			.. "then dapui opens, sends both lines to DAP REPL, and returns to normal mode",
		function()
			open_scratch_buf({ "x = 1", "y = 2" })
			send_de("Vj")

			assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))
			assert.are.equal("n", vim.api.nvim_get_mode().mode)
			local repl_lines = get_dap_repl_lines()
			assert.is_not_nil(repl_lines)
			assert.is_true(vim.tbl_contains(repl_lines, "dap> x = 1"))
			assert.is_true(vim.tbl_contains(repl_lines, "y = 2"))
		end
	)

	it(
		"given a multi-line visual-block selection, when pressing <leader>de, "
			.. "then dapui opens, sends the block lines to DAP REPL, and returns to normal mode",
		function()
			open_scratch_buf({ "aa11bb", "cc22dd" })
			vim.api.nvim_win_set_cursor(0, { 1, 2 })
			send_de("<C-v>jl")

			assert.are.same(2, #vim.api.nvim_tabpage_list_wins(0))
			assert.are.equal("n", vim.api.nvim_get_mode().mode)
			local repl_lines = get_dap_repl_lines()
			assert.is_not_nil(repl_lines)
			assert.is_true(vim.tbl_contains(repl_lines, "dap> 11"))
			assert.is_true(vim.tbl_contains(repl_lines, "22"))
		end
	)

	it("given Neovim with cmp-dap installed, when inspecting registered cmp sources, then dap is registered", function()
		local registered = vim.tbl_map(function(s)
			return s.name
		end, require("cmp").get_registered_sources())
		assert.is_true(vim.tbl_contains(registered, "dap"))
	end)

	it(
		"given an open dapui REPL window, when inspecting cmp config on the real dap-repl buffer, "
			.. "then dap source is active and enabled",
		function()
			local main_win = vim.api.nvim_get_current_win()
			require("dapui").open()
			local repl_win = vim.iter(vim.api.nvim_tabpage_list_wins(0)):find(function(w)
				return w ~= main_win
			end)
			assert.is_not_nil(repl_win)
			vim.api.nvim_set_current_win(repl_win)

			assert.are.same({ "dap" }, get_cmp_source_names())
			assert.is_true(require("cmp").get_config().enabled())
		end
	)

	it("given a dapui_watches buffer, when inspecting cmp config, then dap source is active", function()
		local buf = open_scratch_buf({})
		vim.bo[buf].filetype = "dapui_watches"
		assert.are.same({ "dap" }, get_cmp_source_names())
	end)

	it("given a dapui_hover buffer, when inspecting cmp config, then dap source is active", function()
		local buf = open_scratch_buf({})
		vim.bo[buf].filetype = "dapui_hover"
		assert.are.same({ "dap" }, get_cmp_source_names())
	end)

	it("given a non-DAP prompt buffer, when evaluating cmp enabled, then it returns false", function()
		local buf = open_scratch_buf({})
		vim.bo[buf].buftype = "prompt"
		vim.bo[buf].filetype = "TelescopePrompt"
		assert.is_false(require("cmp").get_config().enabled())
	end)

	it("given a normal python buffer, when evaluating cmp enabled, then it returns true", function()
		local buf = open_scratch_buf({})
		vim.bo[buf].buftype = ""
		vim.bo[buf].filetype = "python"
		assert.is_true(require("cmp").get_config().enabled())
	end)

	it("given Neovim with dap config, when requiring nvim-dap-virtual-text, then it fails to load", function()
		assert.is_false((pcall(require, "nvim-dap-virtual-text")))
	end)

	it(
		"given Mason debugpy installed, when resolving dap.adapters.python, "
			.. "then it points to mason debugpy venv python",
		function()
			local expected_python = vim.fn.stdpath("data") .. "/mason/packages/debugpy/venv/bin/python"
			assert.are.same(1, vim.fn.executable(expected_python))
			assert.are.same(expected_python, require("plugins.dap").get_python_adapter())

			local resolved_adapter
			require("dap").adapters.python(function(adapter)
				resolved_adapter = adapter
			end, { type = "python", request = "launch" })

			assert.is_not_nil(resolved_adapter)
			assert.are.same("executable", resolved_adapter.type)
			assert.are.same(expected_python, resolved_adapter.command)
			assert.are.same({ "-m", "debugpy.adapter" }, resolved_adapter.args)
		end
	)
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

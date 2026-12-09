local autoread_group = vim.api.nvim_create_augroup("HyperFastAutoread", { clear = true })

vim.api.nvim_create_autocmd(
	{ "FocusGained", "BufEnter", "CursorHold", "CursorHoldI", "WinEnter", "TermClose", "TermLeave" },
	{
		group = autoread_group,
		desc = "Synchronize file state with disk",
		callback = function()
			if vim.fn.getcmdwintype() == "" and vim.api.nvim_get_mode().mode ~= "c" then
				vim.schedule(function()
					pcall(vim.cmd, "checktime")
				end)
			end
		end,
	}
)

vim.api.nvim_create_autocmd("BufWritePre", {
	group = autoread_group,
	pattern = "*",
	desc = "Synchronize unmodified buffer with disk before writing",
	callback = function(args)
		local bufnr = args.buf
		if vim.api.nvim_buf_is_valid(bufnr) and not vim.api.nvim_get_option_value("modified", { buf = bufnr }) then
			pcall(vim.cmd, "checktime " .. bufnr)
		end
	end,
})

vim.api.nvim_create_autocmd("FileChangedShell", {
	group = autoread_group,
	pattern = "*",
	desc = "Automatically reload files changed on disk if buffer is unmodified",
	callback = function(args)
		local bufnr = args.buf
		if vim.api.nvim_buf_is_valid(bufnr) and not vim.api.nvim_get_option_value("modified", { buf = bufnr }) then
			vim.v.fcs_choice = "reload"
		else
			vim.v.fcs_choice = "ask"
		end
	end,
})

vim.api.nvim_create_autocmd("FileChangedShellPost", {
	group = autoread_group,
	pattern = "*",
	desc = "Notify when a buffer is reloaded from disk",
	callback = function()
		vim.notify(
			"File changed on disk and reloaded: " .. vim.fn.expand("<afile>"),
			vim.log.levels.INFO,
			{ title = "Autoread" }
		)
	end,
})

---
-- Autocommand setup for DAP project config (secured via vim.secure.read)
---
local dap_project_group = vim.api.nvim_create_augroup("DapProjectConfig", { clear = true })
local checked_dap_configs = {}

local function load_project_dap_config()
	-- Skip project configuration if the trust verification API is unavailable
	if not (vim.secure and type(vim.secure.read) == "function") then
		return
	end

	local dap_config_path = vim.fn.getcwd() .. "/dap_config.lua"
	local stat = vim.uv.fs_stat(dap_config_path)
	if not stat or vim.fn.filereadable(dap_config_path) ~= 1 then
		checked_dap_configs[dap_config_path] = nil
		return
	end

	local mtime_key = tostring(stat.mtime.sec) .. ":" .. tostring(stat.mtime.nsec)
	if checked_dap_configs[dap_config_path] == mtime_key then
		return
	end

	-- Record before vim.secure.read so ignored/denied files are not re-prompted in this session
	checked_dap_configs[dap_config_path] = mtime_key

	local contents = vim.secure.read(dap_config_path)
	if contents and contents ~= "" then
		local chunk, err = load(contents, "@" .. dap_config_path)
		if chunk then
			local ok, run_err = pcall(chunk)
			if ok then
				vim.notify("Loaded project-specific DAP configuration", vim.log.levels.INFO, { title = "DAP" })
			else
				vim.notify("Error executing DAP config: " .. tostring(run_err), vim.log.levels.ERROR, { title = "DAP" })
			end
		else
			vim.notify("Error parsing DAP config: " .. tostring(err), vim.log.levels.ERROR, { title = "DAP" })
		end
	end
end

vim.api.nvim_create_autocmd("FileType", {
	group = dap_project_group,
	pattern = { "python", "cpp", "kotlin" },
	desc = "Load project DAP config on file open",
	callback = load_project_dap_config,
})

vim.api.nvim_create_autocmd("BufWritePost", {
	group = dap_project_group,
	pattern = "*/dap_config.lua",
	desc = "Reload project-specific DAP config on save",
	callback = function()
		checked_dap_configs[vim.fn.getcwd() .. "/dap_config.lua"] = nil
		local ok, err = pcall(load_project_dap_config)
		if not ok then
			vim.notify("Failed to reload project DAP config: " .. tostring(err), vim.log.levels.ERROR)
		end
	end,
})

-- Disable persistent undo for temporary and ephemeral files
local undo_filter_group = vim.api.nvim_create_augroup("UndoFilter", { clear = true })
vim.api.nvim_create_autocmd({ "FileType", "BufWritePre" }, {
	group = undo_filter_group,
	pattern = { "gitcommit", "gitrebase", "/tmp/*", "*.tmp" },
	desc = "Disable persistent undo for temporary and ephemeral files",
	callback = function()
		vim.opt_local.undofile = false
	end,
})

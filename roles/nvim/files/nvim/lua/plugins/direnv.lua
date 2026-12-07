return {
	"direnv/direnv.vim",
	lazy = false,
	priority = 1000,
	config = function()
		local group = vim.api.nvim_create_augroup("direnv_env_reload", { clear = true })
		local function reload_env()
			vim.cmd("silent! DirenvExport")
		end
		vim.api.nvim_create_autocmd("BufWritePost", {
			group = group,
			pattern = { ".env", ".env-*", ".env.*" },
			callback = reload_env,
		})
		vim.api.nvim_create_autocmd("FocusGained", {
			group = group,
			pattern = "*",
			callback = reload_env,
		})
	end,
}

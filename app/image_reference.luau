local M = {}

-- Image recipes name a build target, so a digest alone is not a writable tag.
-- Repository path separators follow the Docker reference grammar.
local function valid_path(path)
	if #path == 0 or path:sub(1, 1) == "/" or path:sub(-1) == "/" or path:find("//", 1, true) then
		return false
	end
	for component in path:gmatch("[^/]+") do
		local normalised = component:gsub("%-+", "."):gsub("__", "."):gsub("_", ".")
		if not normalised:match("^[a-z0-9][a-z0-9.]*$")
			or normalised:sub(-1) == "." or normalised:find("..", 1, true)
		then
			return false
		end
	end
	return true
end

local function valid_registry(host)
	local ipv6, port = host:match("^(%[[%x:]+%]):(%d+)$")
	if not ipv6 then
		ipv6 = host:match("^(%[[%x:]+%])$")
	end
	if ipv6 then
		return ipv6:find(":", 1, true) ~= nil and (not port or #port > 0)
	end

	local domain = host:match("^([^:]+):%d+$") or host
	if domain:sub(1, 1) == "." or domain:sub(-1) == "." or domain:find("..", 1, true) then
		return false
	end
	for label in domain:gmatch("[^.]+") do
		if not label:match("^[A-Za-z0-9][A-Za-z0-9%-]*$") or label:sub(-1) == "-" then
			return false
		end
	end
	return #domain > 0
end

function M.normalised_tag(value)
	local path, tag = value:match("^(.-):([A-Za-z0-9_][A-Za-z0-9_.%-]*)$")
	if not path then
		path = value
		tag = "latest"
	end
	if #path == 0 or #path > 255 or #tag > 128 then
		return nil
	end

	local first_segment, remaining = path:match("^([^/]+)/(.*)$")
	local registry = "docker.io"
	if first_segment and (first_segment == "localhost" or first_segment:find("[.:]") or first_segment ~= first_segment:lower()) then
		if not valid_registry(first_segment) then
			return nil
		end
		registry = first_segment:lower()
		if registry == "index.docker.io" then
			registry = "docker.io"
		end
		path = remaining
	end
	if not valid_path(path) then
		return nil
	end
	if registry == "docker.io" and not path:find("/", 1, true) then
		path = "library/" .. path
	end
	return registry .. "/" .. path .. ":" .. tag
end

return M

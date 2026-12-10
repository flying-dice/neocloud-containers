-- Containers: image recipes, plus a read-only window onto the containers of one operator-approved scope.
--
-- A sealed app (.app.ntar) that carries its own native HTTP client, `hyper`, at native/hyper.so and reaches it as `@hyper`.
-- The library loads only where the operator granted this app the native module `hyper`; without the grant the app still
-- loads, keeps recipes and answers, and every route that needs the provider says so.
--
-- The app holds no Docker socket, command line, host path or filesystem power. Containers belong to the operator's
-- Docker provider (spec/neocloud/a7-containers-provider/provider.py), which lists and inspects the containers that carry
-- one scope label and nothing else. This app forwards two read operations to the one origin the node admin configured and
-- never invents a path, flag, command, image or URL. Building, starting, stopping, removing, logs and exec are not supported
-- and say so (501).
--
-- Node-admin configuration (app secrets, `PUT /api/apps/<app>/secrets/<NAME>`; secrets keep the sealed bytes the same):
--   CONTAINERS_ACCESS_SHA256   SHA-256 (hex) of the bearer a caller must send to /api/docker and /api/containers.
--                              Unset: those routes answer 503 access-not-configured.
--   CONTAINERS_PROVIDER_URL    exactly http://127.0.0.1:<port>: the provider's origin. Any other URL is refused here.
--   CONTAINERS_PROVIDER_TOKEN  the provider's bearer. Never logged, never returned.
local http = require("@neocloud/http")
local sql = require("@neocloud/sql")
local env = require("@neocloud/env")
local hash = require("@neoc/hash")
local hex = require("@neoc/hex")
local hmac = require("@neoc/hmac")
local tracing = require("@neoc/tracing")
local image_reference = require("./image_reference")

-- Show up on the NeoCloud desktop (flying-dice/neocloud-apps owns the shared `registry` namespace and this app
-- allowlists its URI in neocloud.json). The entry updates whenever the app loads.
pcall(function()
	require("kv://apps/registry"):put("containers", {
		title = "Containers", url = "/apps/containers/", icon = "cube_box", color = "#0a6ea8",
		description = "Docker containers and image recipes.",
	})
end)

local setup_done = false

local function setup()
	if setup_done then
		return
	end
	sql.batch({
		{ sql = "SELECT pg_advisory_xact_lock(hashtext(current_schema()))" },
		{ sql = [[
			CREATE TABLE IF NOT EXISTS image_recipes (
				id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
				name text NOT NULL,
				image_key text NOT NULL CONSTRAINT image_recipes_image_key UNIQUE,
				dockerfile text NOT NULL
			)
		]] },
	})
	setup_done = true
end

local function reply(status, text, field)
	return http.response(status, { error = text, field = field })
end

local function read_recipe(req)
	local ok, name, dockerfile = pcall(function()
		local body = req:json()
		return body:get("name"), body:get("dockerfile")
	end)
	if not ok then
		return nil, reply(400, "Send the image name and Dockerfile as a JSON object.")
	end
	if type(name) ~= "string" then
		return nil, reply(400, "Enter a valid Docker image name such as workspace/app:latest.", "name")
	end
	name = name:match("^%s*(.-)%s*$")
	local key = image_reference.normalised_tag(name)
	if not key then
		return nil, reply(400, "Enter a valid Docker image name such as workspace/app:latest.", "name")
	end
	if type(dockerfile) ~= "string" or not dockerfile:find("%S") then
		return nil, reply(400, "Enter a Dockerfile.", "dockerfile")
	end
	if dockerfile:find("\0", 1, true) then
		return nil, reply(400, "The Dockerfile cannot contain a null character.", "dockerfile")
	end
	return { name = name, key = key, dockerfile = dockerfile }
end

local function first(statement, params)
	local rows = sql.query(statement, params)
	return rows:get(1)
end

local function document(statement, params)
	local row = first(statement, params)
	return row and row:get("doc")
end

local NO_STORE = { ["cache-control"] = "no-store" }
local JSON_STORE = { ["cache-control"] = "no-store", ["content-type"] = "application/json" }
local NOT_GRANTED = "The native HTTP capability (hyper) has not been granted to this app."

local function refuse(status, code, text, extra)
	local body = { error = text, code = code }
	if extra then
		for k, v in pairs(extra) do
			body[k] = v
		end
	end
	return http.response(status, body, NO_STORE)
end

local function authorize_workspace(req)
	local fetch_site = req:header("sec-fetch-site")
	local message = "Send this change from the Containers workspace."
	if fetch_site and fetch_site ~= "same-origin" and fetch_site ~= "none" then
		return refuse(403, "workspace-origin", message)
	end
	-- The custom header makes cross-origin browser writes require a CORS preflight.
	if req.method ~= "GET" and req.method ~= "HEAD" and req:header("x-workspace-request") ~= "1" then
		return refuse(403, "workspace-request", message)
	end
	return nil
end

-- Who may use the Docker routes: a caller that holds the bearer whose digest the operator configured.
local function authorize(req)
	local digest = env.get("CONTAINERS_ACCESS_SHA256")
	if type(digest) ~= "string" or #digest ~= 64 or not digest:match("^%x+$") then
		return refuse(503, "access-not-configured", "This deployment is waiting for the operator to configure access.")
	end
	local token = (req:header("authorization") or ""):match("^Bearer (%x+)$")
	if not token or #token ~= 64 or not hmac.verify(hex.encode(hash.hash("sha256", token)), digest:lower()) then
		return refuse(401, "unauthorized", "Enter the application access code.")
	end
	return nil
end

-- The provider: configured, and exactly a loopback origin. `nil, reason` otherwise.
local function provider()
	local url, token = env.get("CONTAINERS_PROVIDER_URL"), env.get("CONTAINERS_PROVIDER_TOKEN")
	if type(url) ~= "string" or type(token) ~= "string" or token == "" then
		return nil, "not-configured"
	end
	if not url:match("^http://127%.0%.0%.1:%d+$") then
		return nil, "not-loopback"
	end
	return { url = url, token = token }, nil
end

local PROVIDER_PROBLEM = {
	["not-configured"] = "This NeoCloud node has no Docker provider. You can still keep image recipes here.",
	["not-loopback"] = "The Docker provider address must be on this machine (http://127.0.0.1:<port>).",
	["unreachable"] = "The Docker provider is not answering.",
}

-- Required on first use, not at load: an app that was not granted `hyper` still loads; what fails is the call that needs it.
local function load_hyper()
	local ok, found = pcall(require, "@hyper")
	if ok then
		return found
	end
	return nil
end

-- One GET to the provider through the app's own hyper, on a fixed route written in this app. Returns the response, or a
-- ready answer for the caller when there is nothing to relay.
local function ask(path, operation)
	local p, why = provider()
	if not p then
		return nil, refuse(503, "docker-provider-unavailable", PROVIDER_PROBLEM[why], { reason = why })
	end
	local hyper = load_hyper()
	if hyper == nil then
		tracing.warn("the native hyper module is not granted", { operation = operation })
		return nil, refuse(403, "native-http-not-granted", NOT_GRANTED)
	end
	local res, err = hyper.get(p.url .. path, {
		headers = { authorization = "Bearer " .. p.token, accept = "application/json" },
		timeout = 8,
		connect_timeout = 3,
		follow_redirects = false,
		max_body = 1048576,
	})
	if res == nil then
		tracing.warn("could not reach the Docker provider", { error = tostring(err.message), kind = err.kind, operation = operation })
		return nil, refuse(503, "docker-provider-unavailable", PROVIDER_PROBLEM["unreachable"], { reason = "unreachable" })
	end
	if res.status == 401 then
		tracing.warn("the Docker provider refused the app's credential", { operation = operation })
		return nil, refuse(502, "docker-provider-rejected-credential", "The Docker provider refused this app's credential.")
	end
	return res, nil
end

-- The provider's answer, passed on as the text it is.
local function relay(res)
	return http.response(res.status, res.body, JSON_STORE)
end

local function not_supported(what)
	return refuse(501, "docker-operation-not-supported",
		what .. " is not supported: this Docker provider only lists and inspects the containers of its scope.")
end

-- /api/docker and /api/containers...: authorized callers only, read-only, two operations.
local function docker_route(req, path)
	local read_only = req.method == "GET"
	if path == "/api/docker" or path == "/api/containers" or path:match("^/api/containers/%x+$") then
		if not read_only then
			return http.response(405, { error = "Read-only: use GET.", code = "read-only" }, { allow = "GET", ["cache-control"] = "no-store" })
		end
		if path == "/api/docker" then
			local res, answer = ask("/v1/health", "health")
			return res and relay(res) or answer
		elseif path == "/api/containers" then
			local res, answer = ask("/v1/containers", "list_containers")
			return res and relay(res) or answer
		end
		local id = path:match("^/api/containers/(%x+)$")
		if #id < 12 or #id > 64 or id ~= id:lower() then
			return refuse(404, "not-found", "No such container in this scope.")
		end
		local res, answer = ask("/v1/containers/" .. id, "inspect_container")
		return res and relay(res) or answer
	end
	return not_supported("This Docker operation")
end

local function save(req, id)
	local recipe, problem = read_recipe(req)
	if not recipe then
		return problem
	end

	if not id then
		local doc = document([[
			INSERT INTO image_recipes (name, image_key, dockerfile) VALUES ($1, $2, $3)
			ON CONFLICT (image_key) DO NOTHING
			RETURNING json_build_object('id', id, 'name', name, 'dockerfile', dockerfile) AS doc
		]], { recipe.name, recipe.key, recipe.dockerfile })
		if not doc then
			return reply(409, "A recipe already uses this image name.", "name")
		end
		return http.response(201, doc)
	end

	local ok, doc = pcall(document, [[
		UPDATE image_recipes SET name = $1, image_key = $2, dockerfile = $3 WHERE id = $4
		RETURNING json_build_object('id', id, 'name', name, 'dockerfile', dockerfile) AS doc
	]], { recipe.name, recipe.key, recipe.dockerfile, id })
	if not ok then
		if tostring(doc):find("image_recipes_image_key", 1, true) then
			return reply(409, "A recipe already uses this image name.", "name")
		end
		error(doc)
	end
	if not doc then
		return reply(404, "This recipe no longer exists.")
	end
	return doc
end

http.on_request(function(req)
	if req.method == "GET" and req.path == "/api/health" then
		return { status = "ok" }
	end
	local path = req.path
	if path == "/api/workspace/docker" or path == "/api/workspace/containers" or path:match("^/api/workspace/containers/%x+$") then
		local denied = authorize_workspace(req)
		if denied then
			return denied
		end
		return docker_route(req, (path:gsub("^/api/workspace/", "/api/")))
	end
	if path:match("^/api/recipes/%d+/build$") then
		return not_supported("Building an image from a recipe")
	end
	if req.path == "/api/docker" or req.path == "/api/containers" or req.path:match("^/api/containers/")
		or req.path == "/api/images" or req.path:match("^/api/images/") or req.path == "/api/networks"
		or req.path == "/api/volumes" or req.path == "/api/exec"
	then
		local denied = authorize(req)
		if denied then
			return denied
		end
		return docker_route(req, path)
	end
	if path == "/api/recipes" or path:match("^/api/recipes/%d+$") then
		local denied = authorize_workspace(req)
		if denied then
			return denied
		end
	end
	if path == "/api/recipes" then
		setup()
		if req.method == "GET" then
			return document([[
				SELECT json_build_object('recipes', coalesce(json_agg(
					json_build_object('id', id, 'name', name) ORDER BY name, id
				), '[]'::json)) AS doc FROM image_recipes
			]])
		end
		if req.method == "POST" then
			return save(req)
		end
		return http.response(405, { error = "Use GET or POST for the recipes collection." }, { allow = "GET, POST" })
	end

	local raw_id = req.path:match("^/api/recipes/([1-9]%d*)$")
	local id = raw_id and #raw_id <= 10 and tonumber(raw_id)
	if id and id <= 2147483647 then
		setup()
		if req.method == "GET" then
			local doc = document([[
				SELECT json_build_object('id', id, 'name', name, 'dockerfile', dockerfile) AS doc
				FROM image_recipes WHERE id = $1
			]], { id })
			return doc or reply(404, "This recipe no longer exists.")
		end
		if req.method == "PUT" then
			return save(req, id)
		end
		if req.method == "DELETE" then
			local removed = sql.exec("DELETE FROM image_recipes WHERE id = $1", { id })
			if removed == 0 then
				return reply(404, "This recipe no longer exists.")
			end
			return http.response(204)
		end
		return http.response(405, { error = "Use GET, PUT or DELETE for an image recipe." }, { allow = "GET, PUT, DELETE" })
	end

	return reply(404, "Not found.")
end)

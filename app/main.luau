local http = require("neocloud:http")
local sql = require("neocloud:sql")
local image_reference = require("image_reference")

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

local function unavailable()
	return http.response(503, {
		status = "unavailable",
		code = "docker-provider-unavailable",
		error = "This NeoCloud node has no Docker provider. You can still keep image recipes here.",
	})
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
	if req.path == "/api/docker" or req.path:match("^/api/recipes/%d+/build$") then
		return unavailable()
	end
	if req.path == "/api/recipes" then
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

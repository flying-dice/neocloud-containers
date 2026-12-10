"""Check the real Luau access routes with an unavailable Docker provider."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


APP = Path(__file__).resolve().parents[1] / "app" / "main.luau"
RUNNER = r"""
local config, route = {}, nil
local sql_runs = 0
local modules = {
	["@neocloud/http"] = {
		on_request = function(callback) route = callback end,
		response = function(status, body) return { status = status, body = body } end,
	},
	["@neocloud/env"] = { get = function(name) return config[name] end },
	["@neocloud/sql"] = {
		batch = function() sql_runs += 1 end,
		exec = function()
			sql_runs += 1
			return 1
		end,
	},
	["@neoc/tracing"] = { warn = function() end },
	["@neoc/hash"] = { hash = function(_, token) return token end },
	["@neoc/hex"] = { encode = function(text) return text end },
	["@neoc/hmac"] = { verify = function(actual, expected) return actual == expected end },
	["./image_reference"] = {},
}
load_app(function(name) return assert(modules[name], name) end)

local browser_path = "/api/workspace/containers"
local agent_path = "/api/containers"
local code = string.rep("1", 64)
local function send(method, path, headers)
	local request = { method = method, path = path, header = function(_, name) return (headers or {})[name] end }
	return route(request)
end

assert(send("GET", agent_path).body.code == "access-not-configured", "standalone must require configuration")
config.CONTAINERS_ACCESS_SHA256 = code
assert(send("GET", agent_path).status == 401, "standalone requires the bearer")
assert(send("GET", browser_path).body.code == "docker-provider-unavailable", "workspace reads reach the provider without a code")
assert(send("GET", browser_path, { ["sec-fetch-site"] = "same-site" }).status == 403)
for _, recipe in {
	{ method = "POST", path = "/api/recipes" }, { method = "PUT", path = "/api/recipes/1" },
	{ method = "DELETE", path = "/api/recipes/1" },
} do
	assert(send(recipe.method, recipe.path).status == 403, "write needs the workspace header")
	assert(send(recipe.method, recipe.path, { ["x-workspace-request"] = "1", ["sec-fetch-site"] = "cross-site" }).status == 403)
end
assert(sql_runs == 0, "workspace refusals must precede SQL operations")
local trusted = { ["x-workspace-request"] = "1", ["sec-fetch-site"] = "same-origin" }
assert(send("DELETE", "/api/recipes/1", trusted).status == 204)
assert(send("POST", browser_path .. "/0123456789ab", trusted).status == 405, "Docker routes stay read-only")
assert(send("POST", browser_path .. "/0123456789ab/start", trusted).status == 404)
assert(send("GET", agent_path).status == 401, "the compatibility API still needs a bearer")
assert(send("GET", agent_path, { authorization = "Bearer " .. code }).body.code == "docker-provider-unavailable")
print("Containers route access checks passed")
"""

if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lute", default="lute")
    args = parser.parse_args()
    with TemporaryDirectory() as isolated:
        test = Path(isolated) / "test.luau"
        test.write_text("local function load_app(require)\n" + APP.read_text(encoding="utf-8")
                        + "\nend\n" + RUNNER, encoding="utf-8")
        subprocess.run([args.lute, "run", str(test)], check=True)

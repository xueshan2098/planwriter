import json
import subprocess
import os as subprocess_os

class MCPServerInstance:
    def __init__(self, server_id: str, command: str, args: list[str], env: dict):
        self.id = server_id
        self.command = command
        self.args = args
        self.env = env
        self.process: subprocess.Popen | None = None
        self.tools: list[dict] = []

class MCPEngine:
    def __init__(self):
        self._servers: dict[str, MCPServerInstance] = {}

    async def start(self, server_id: str, command: str, args: list[str] | None = None, env: dict | None = None) -> bool:
        if server_id in self._servers:
            return True
        try:
            instance = MCPServerInstance(server_id, command, args or [], env or {})
            merged_env = {**subprocess_os.environ, **(env or {})}
            instance.process = subprocess.Popen(
                [command] + (args or []),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env=merged_env, text=True,
            )
            self._servers[server_id] = instance
            return True
        except Exception:
            return False

    async def stop(self, server_id: str):
        instance = self._servers.pop(server_id, None)
        if instance and instance.process:
            instance.process.terminate()
            try:
                instance.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                instance.process.kill()

    async def list_tools(self, server_id: str) -> list[dict]:
        instance = self._servers.get(server_id)
        if not instance:
            return []
        if instance.tools:
            return instance.tools
        try:
            request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
            if instance.process and instance.process.stdin:
                instance.process.stdin.write(request + "\n")
                instance.process.stdin.flush()
                line = instance.process.stdout.readline()
                resp = json.loads(line)
                instance.tools = resp.get("result", {}).get("tools", [])
        except Exception:
            pass
        return instance.tools

    async def call_tool(self, server_id: str, tool_name: str, args: dict) -> str:
        instance = self._servers.get(server_id)
        if not instance or not instance.process:
            return json.dumps({"error": "Server not running"})
        try:
            request = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool_name, "arguments": args}})
            instance.process.stdin.write(request + "\n")
            instance.process.stdin.flush()
            line = instance.process.stdout.readline()
            return line
        except Exception as e:
            return json.dumps({"error": str(e)})

    async def health(self, server_id: str) -> bool:
        instance = self._servers.get(server_id)
        return instance is not None and instance.process is not None and instance.process.poll() is None

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.mcp_server import MCPServer
from app.services.mcp_engine import MCPEngine

router = APIRouter(prefix="/api/mcp", tags=["mcp"])
mcp_engine = MCPEngine()

@router.get("/servers")
async def list_servers(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(MCPServer))
    return list(result.scalars().all())

@router.post("/servers")
async def add_server(data: dict, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    srv = MCPServer(name=data["name"], command=data["command"],
                     args=data.get("args", []), env=data.get("env", {}))
    db.add(srv)
    await db.commit()
    if data.get("auto_start", True):
        await mcp_engine.start(srv.id, srv.command, srv.args, srv.env)
        srv.status = "running"
    await db.commit()
    return srv

@router.post("/servers/{server_id}/start")
async def start_server(server_id: str, db: AsyncSession = Depends(get_db)):
    srv = await db.get(MCPServer, server_id)
    if not srv: raise HTTPException(404, detail="MCP 服务器不存在")
    ok = await mcp_engine.start(server_id, srv.command, srv.args, srv.env)
    srv.status = "running" if ok else "error"
    await db.commit()
    return {"status": srv.status}

@router.post("/servers/{server_id}/stop")
async def stop_server(server_id: str, db: AsyncSession = Depends(get_db)):
    await mcp_engine.stop(server_id)
    srv = await db.get(MCPServer, server_id)
    if srv: srv.status = "stopped"; await db.commit()
    return {"status": "stopped"}

@router.get("/servers/{server_id}/tools")
async def list_server_tools(server_id: str):
    return await mcp_engine.list_tools(server_id)

@router.post("/servers/{server_id}/tools/{tool_name}/call")
async def call_tool(server_id: str, tool_name: str, args: dict = {}):
    return await mcp_engine.call_tool(server_id, tool_name, args)

#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from aiohttp import web
import asyncio

async def handle(request):
    return web.json_response({"status": "ok", "message": "API is working"})

async def main():
    app = web.Application()
    app.router.add_get("/test", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()
    print("[+] Test server running on http://localhost:8080/test")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())

# web_server.py
from aiohttp import web
import asyncio

async def handle_ping(request):
    """Простой эндпоинт для пингов"""
    return web.Response(text="Bot is alive!")

async def init_app():
    app = web.Application()
    app.router.add_get('/', handle_ping)
    app.router.add_get('/ping', handle_ping)
    return app

def run_web_server():
    app = asyncio.get_event_loop().run_until_complete(init_app())
    web.run_app(app, host='0.0.0.0', port=8080)

if __name__ == '__main__':
    run_web_server()
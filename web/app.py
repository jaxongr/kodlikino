import asyncio
from aiohttp import web
import aiosqlite
import jinja2
import aiohttp_jinja2
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_PATH, WEB_PORT, WEB_SECRET_KEY, ADMIN_IDS


async def get_stats():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute("SELECT COUNT(*) as count FROM users")
        users_count = (await cursor.fetchone())[0]

        cursor = await db.execute("SELECT COUNT(*) as count FROM movies")
        movies_count = (await cursor.fetchone())[0]

        from datetime import datetime
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor = await db.execute(
            "SELECT COUNT(*) FROM subscriptions WHERE status = 'approved' AND expires_at > ?", (now,)
        )
        active_subs = (await cursor.fetchone())[0]

        cursor = await db.execute(
            "SELECT COUNT(*) FROM subscriptions WHERE status = 'pending'"
        )
        pending_subs = (await cursor.fetchone())[0]

        today = datetime.now().strftime("%Y-%m-%d")
        cursor = await db.execute(
            "SELECT COUNT(*) FROM stats WHERE watched_at LIKE ?", (f"{today}%",)
        )
        today_views = (await cursor.fetchone())[0]

        cursor = await db.execute("SELECT * FROM movies ORDER BY views DESC LIMIT 10")
        top_movies = await cursor.fetchall()

        cursor = await db.execute("SELECT * FROM users ORDER BY joined_at DESC LIMIT 20")
        recent_users = await cursor.fetchall()

        cursor = await db.execute(
            "SELECT * FROM subscriptions WHERE status = 'pending' ORDER BY requested_at DESC"
        )
        pending_list = await cursor.fetchall()

        return {
            "users_count": users_count,
            "movies_count": movies_count,
            "active_subs": active_subs,
            "pending_subs": pending_subs,
            "today_views": today_views,
            "top_movies": top_movies,
            "recent_users": recent_users,
            "pending_list": pending_list,
        }


async def get_all_movies():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM movies ORDER BY added_at DESC")
        return await cursor.fetchall()


async def get_all_users():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users ORDER BY joined_at DESC")
        return await cursor.fetchall()


# === ROUTES ===

async def login_page(request):
    return aiohttp_jinja2.render_template("login.html", request, {})


async def login_post(request):
    data = await request.post()
    password = data.get("password", "")
    if password == WEB_SECRET_KEY:
        resp = web.HTTPFound("/dashboard")
        resp.set_cookie("auth", WEB_SECRET_KEY, max_age=86400)
        return resp
    return aiohttp_jinja2.render_template("login.html", request, {"error": "Parol noto'g'ri!"})


def check_auth(request):
    return request.cookies.get("auth") == WEB_SECRET_KEY


async def dashboard(request):
    if not check_auth(request):
        raise web.HTTPFound("/login")
    stats = await get_stats()
    return aiohttp_jinja2.render_template("dashboard.html", request, stats)


async def movies_page(request):
    if not check_auth(request):
        raise web.HTTPFound("/login")
    movies = await get_all_movies()
    return aiohttp_jinja2.render_template("movies.html", request, {"movies": movies})


async def users_page(request):
    if not check_auth(request):
        raise web.HTTPFound("/login")
    users = await get_all_users()
    return aiohttp_jinja2.render_template("users.html", request, {"users": users})


async def logout(request):
    resp = web.HTTPFound("/login")
    resp.del_cookie("auth")
    return resp


def create_app():
    app = web.Application()

    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    aiohttp_jinja2.setup(app, loader=jinja2.FileSystemLoader(template_dir))

    app.router.add_get("/", lambda r: web.HTTPFound("/login"))
    app.router.add_get("/login", login_page)
    app.router.add_post("/login", login_post)
    app.router.add_get("/dashboard", dashboard)
    app.router.add_get("/movies", movies_page)
    app.router.add_get("/users", users_page)
    app.router.add_get("/logout", logout)

    static_dir = os.path.join(os.path.dirname(__file__), "static")
    app.router.add_static("/static/", static_dir)

    return app


if __name__ == "__main__":
    app = create_app()
    web.run_app(app, port=WEB_PORT)

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .routers.admin import router as admin_router
from .routers.auth import router as auth_router
from .routers.category import router as category_router
from .routers.hotel import router as hotel_router
from .routers.room_block import router as room_block_router
from .routers.room_type import router as room_type_router
from .routers.roomrent import router as roomrent_router
from .routers.user import router as user_router

UPLOADS_DIR = Path(__file__).resolve().parents[1] / "uploads"

app = FastAPI(title="Hotel_reservation", description="Just a Description for Backend of hotel reservation system", version="0.0.1")
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

@app.middleware("http")
async def revalidate_uploads(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/uploads"):
        response.headers["Cache-Control"] = "no-cache"
    return response
origins = ["http://localhost:5432", "http://localhost:3000"]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


app.include_router(auth_router, prefix="/api")
app.include_router(user_router, prefix="/api")
app.include_router(hotel_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(category_router, prefix="/api")
app.include_router(room_type_router, prefix="/api")
app.include_router(room_block_router, prefix="/api")
app.include_router(roomrent_router, prefix="/api")

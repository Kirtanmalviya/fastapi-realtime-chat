from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import models
from .database import engine
from .routers import messages, users, websocket


models.Base.metadata.create_all(bind=engine)

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(users.router)
app.include_router(messages.router)
app.include_router(websocket.router)


app.mount(
    "/",
    StaticFiles(
        directory="app/static",
        html=True
    ),
    name="static"
)

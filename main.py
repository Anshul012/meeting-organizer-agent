
from fastapi import FastAPI, Request, Depends
from api.meeting import router as meeting_router
from api.agent import router as agent_router
from api.meeting_user_mapping import router as meeting_user_mapping_router
from api.auth import router as auth_router
from api.user import router as user_router
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from dependencies.auth import get_current_user
from core.config import PROJECT_ROOT

app = FastAPI()

app.mount(
    "/static",
    StaticFiles(directory=PROJECT_ROOT / "web" / "static"),
    name="static"
)

@app.get("/chat", tags=["Frontend"])
async def chat_page(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    return templates.TemplateResponse(
        request=request,
        name="chat.html",
        context={"user": current_user}
    )

# Templates
templates = Jinja2Templates(directory=PROJECT_ROOT / "web" / "templates")


@app.get("/", tags=["Frontend"])
@app.get("/login", tags=["Frontend"])
async def login_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={}
    )


app.include_router(meeting_router)
app.include_router(agent_router)
app.include_router(meeting_user_mapping_router)
app.include_router(auth_router)
app.include_router(user_router)
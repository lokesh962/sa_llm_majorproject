from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import auth, rag, hr

app = FastAPI()

# allow frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # later restrict to localhost:5173
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# include routers
app.include_router(auth.router)
app.include_router(rag.router)
app.include_router(hr.router)


@app.get("/")
def root():
    return {"message": "Enterprise Knowledge AI API Running"}
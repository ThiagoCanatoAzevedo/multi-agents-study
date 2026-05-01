import os
import asyncpg
from contextlib import asynccontextmanager
from fastapi import FastAPI
from dotenv import load_dotenv

from Infrastructure.Graph.Neo4jGraphRepository import Neo4jGraphRepository
from ZAPI.Controllers.AskController import router

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await asyncpg.create_pool(
        os.getenv("POSTGRES_CONNECTION_STRING"),
        min_size=2,
        max_size=10,
    )
    app.state.graph_repo = Neo4jGraphRepository()
    yield
    await app.state.pool.close()
    app.state.graph_repo.driver.close()


app = FastAPI(lifespan=lifespan)
app.include_router(router)
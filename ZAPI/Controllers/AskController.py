from fastapi import APIRouter, Request

from ZAPI.DTOs.AskRequest import AskRequest
from Domain.UseCases.AskQuestion import AskQuestion
from Infrastructure.Vector.PostgresVectorRepository import PostgresVectorRepository
from Infrastructure.LLM.LLMFactory import LLMFactory

router = APIRouter()


@router.post("/ask")
async def ask(req: AskRequest, request: Request):
    llm = await LLMFactory.create_async(req.provider)

    usecase = AskQuestion(
        vector_repo=PostgresVectorRepository(request.app.state.pool),
        graph_repo=request.app.state.graph_repo,
        embed_llm=llm,
        generate_llm=llm,
    )

    return await usecase.execute(req.query, req.strategy)
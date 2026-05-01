import os
import asyncpg
import json
import asyncio
import argparse
from dotenv import load_dotenv

from Infrastructure.Graph.Neo4jGraphRepository import Neo4jGraphRepository
from Infrastructure.Graph.GraphBuilder import GraphBuilder
from Infrastructure.LLM.LLMFactory import LLMFactory

load_dotenv()

MAX_LLM_CONCURRENT = 10
MAX_NEO4J_CONCURRENT = 5


async def process_row(i: int, total: int, r, builder: GraphBuilder, llm_sem, db_sem) -> bool:
    text = r["text"].strip()

    if len(text.split()) < 30:
        return False

    try:
        metadata = json.loads(r["metadata"]) if isinstance(r["metadata"], str) else r["metadata"]
    except Exception:
        print(f"[{i+1}/{total}] ❌ metadata inválido")
        return False

    chunk_id = metadata.get("chunk_id")
    if not chunk_id:
        print(f"[{i+1}/{total}] ❌ chunk_id ausente")
        return False

    print(f"[{i+1}/{total}] Processando chunk {chunk_id}...")

    async with llm_sem:
        ok = await builder.build(text=text, metadata=metadata)

    if ok:
        print(f"[{i+1}/{total}] ✅ {chunk_id}")
    return ok


async def run(provider: str):
    pool = await asyncpg.create_pool(os.getenv("POSTGRES_CONNECTION_STRING"), min_size=2, max_size=10)
    llm = await LLMFactory.create_async(provider)
    embed_llm = await LLMFactory.create_async("local")

    builder = GraphBuilder(
        Neo4jGraphRepository(),
        generate_llm=llm,
        embed_llm=embed_llm
    )

    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT text, metadata FROM documents")

    total = len(rows)
    print(f"\n🚀 Processando {total} chunks...\n")

    llm_sem = asyncio.Semaphore(MAX_LLM_CONCURRENT)
    db_sem = asyncio.Semaphore(MAX_NEO4J_CONCURRENT)

    results = await asyncio.gather(*[
        process_row(i, total, r, builder, llm_sem, db_sem)
        for i, r in enumerate(rows)
    ])

    success = sum(results)
    print(f"\nTotal: {total} | Sucesso: {success} | Falha: {total - success}")
    await pool.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", required=True)
    asyncio.run(run(parser.parse_args().provider))

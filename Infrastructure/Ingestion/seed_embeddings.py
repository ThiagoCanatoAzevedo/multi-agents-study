import os
import uuid
import asyncio
import json
import argparse
import re

from dotenv import load_dotenv
import asyncpg
from llama_index.readers.file import PDFReader
from llama_index.core.node_parser import SentenceSplitter

from Infrastructure.LLM.LLMFactory import LLMFactory
from Infrastructure.LLM.LocalClient import LocalClient  # 🔥 IMPORTANTE

load_dotenv()


def to_pgvector(embedding: list[float]) -> str:
    return "[" + ",".join(map(str, embedding)) + "]"


# 🔥 chunk semântico extra (melhora MUITO)
def semantic_chunk(text: str, max_size=300):
    sentences = re.split(r'(?<=[.!?]) +', text)

    chunks = []
    current = ""

    for s in sentences:
        if len(current) + len(s) <= max_size:
            current += " " + s
        else:
            if current:
                chunks.append(current.strip())
            current = s

    if current:
        chunks.append(current.strip())

    return chunks


async def run(provider: str):

    pool = await asyncpg.create_pool(
        os.getenv("POSTGRES_CONNECTION_STRING"),
        min_size=2,
        max_size=10,
    )

    # 🔥 LLM só para geração (se precisar)
    llm = await LLMFactory.create_async(provider)

    # 🔥 EMBEDDING SEMPRE LOCAL (fixo)
    embed_llm = await LocalClient.create()

    # 🔥 chunk mais agressivo
    splitter = SentenceSplitter(
        chunk_size=300,      # 🔥 menor
        chunk_overlap=80,    # 🔥 maior
    )

    total = 0

    try:
        for file in os.listdir("DomainDocs/docs"):

            if not file.lower().endswith(".pdf"):
                continue

            print(f"\n📄 Processando: {file}")

            reader = PDFReader()
            docs = reader.load_data(f"DomainDocs/docs/{file}")

            nodes = splitter.get_nodes_from_documents(docs)

            prev_chunk_id = None

            for n in nodes:

                base_text = n.text.strip()

                if not base_text or len(base_text.split()) < 20:
                    continue

                # 🔥 quebra ainda mais (semântico)
                sub_chunks = semantic_chunk(base_text, max_size=300)

                for text in sub_chunks:

                    if len(text.split()) < 10:
                        continue

                    chunk_id = str(uuid.uuid4())

                    try:
                        # 🔥 EMBEDDING LOCAL (NUNCA provider)
                        embedding = await embed_llm.embed(text)

                        # 🔥 DEBUG (pode remover depois)
                        if len(embedding) != 1024:
                            raise ValueError(f"Embedding inválido: {len(embedding)}")

                        metadata = {
                            "chunk_id": chunk_id,
                            "file_name": file,
                            "document_type": "pdf",
                            "previous_chunk_id": prev_chunk_id,
                        }

                        async with pool.acquire() as conn:
                            await conn.execute(
                                """
                                INSERT INTO documents (id, text, embedding, metadata)
                                VALUES ($1, $2, $3::vector, $4::jsonb)
                                """,
                                str(uuid.uuid4()),
                                text,
                                to_pgvector(embedding),
                                json.dumps(metadata),
                            )

                        prev_chunk_id = chunk_id
                        total += 1

                    except Exception as e:
                        print(f"  ❌ Erro no chunk: {e}")

        print(f"\n✅ Total de chunks salvos: {total}")

    finally:
        await pool.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", required=True)
    args = parser.parse_args()

    asyncio.run(run(args.provider))
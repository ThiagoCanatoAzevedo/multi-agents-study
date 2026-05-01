import asyncpg


class PostgresVectorRepository:

    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool

    async def search(self, embedding: list[float], top_k: int = 5) -> list[asyncpg.Record]:
        """Busca por similaridade a partir de um vetor externo (list[float])."""

        embedding_str = "[" + ",".join(map(str, embedding)) + "]"

        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT text, metadata
                FROM documents
                ORDER BY embedding <-> $1::vector
                LIMIT $2
                """,
                embedding_str,
                top_k,
            )

        return rows

    async def search_by_chunk_id(self, chunk_id: str, top_k: int = 5) -> list[asyncpg.Record]:
        """
        Busca os chunks mais similares usando o vetor já salvo no banco
        para o chunk_id informado — sem gerar embedding novo.
        """
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT text, metadata
                FROM documents
                WHERE metadata->>'chunk_id' != $1
                ORDER BY embedding <-> (
                    SELECT embedding
                    FROM documents
                    WHERE metadata->>'chunk_id' = $1
                    LIMIT 1
                )
                LIMIT $2
                """,
                chunk_id,
                top_k,
            )

        return rows

    async def fetch_by_chunk_ids(self, chunk_ids: list[str]) -> list[asyncpg.Record]:
        """
        Busca os textos de uma lista de chunk_ids no Postgres.
        Usado pela strategy 'graph' para recuperar o conteúdo dos nós
        retornados pelo Neo4j, que armazena apenas os IDs.
        """
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT text, metadata
                FROM documents
                WHERE metadata->>'chunk_id' = ANY($1::text[])
                """,
                chunk_ids,
            )

        return rows
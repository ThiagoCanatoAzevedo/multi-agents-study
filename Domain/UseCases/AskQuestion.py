import asyncio
import json
from typing import Protocol


_TEXT_KEYS = ("texto", "conteudo", "text")
_VALID_STRATEGIES = ("vector", "graph", "hybrid")


def _get_node_text(props: dict) -> str:
    return next((props[k].strip() for k in _TEXT_KEYS if props.get(k, "").strip()), "")


def _deduplicate(texts: list[str], limit: int = 12) -> str:
    seen, result = set(), []
    for t in texts:
        if t and t not in seen:
            seen.add(t)
            result.append(t)
            if len(result) >= limit:
                break
    return "\n\n".join(result)


def _texts_from_paths(paths: list) -> list[str]:
    return [t for p in paths for side in ("n", "m") if (t := _get_node_text(p.get(side, {}).get("properties", {})))]


def _answer_prompt(query: str, context: str) -> str:
    return f"""Você é um especialista técnico. Responda em português de forma clara e completa.

Use o contexto abaixo para responder. Se a resposta não estiver no contexto, diga que não sabe responder.

PERGUNTA:
{query}

CONTEXTO:
{context}
"""


async def _embed(llm, text: str) -> list[float]:
    if asyncio.iscoroutinefunction(llm.embed):
        return await llm.embed(text)
    return await asyncio.to_thread(llm.embed, text)


def _parse_sources(results) -> list[dict]:
    return [{"text": r["text"], "metadata": json.loads(r["metadata"])} for r in results]


class VectorStrategy:
    def __init__(self, vector_repo):
        self.repo = vector_repo

    async def retrieve(self, query: str, embedding: list[float]) -> tuple[str, dict]:
        results = await self.repo.search(embedding, top_k=10)
        context = _deduplicate([r["text"].strip() for r in results])
        return context, {"strategy": "vector", "sources": _parse_sources(results)}


class GraphStrategy:
    def __init__(self, graph_repo, embed_llm):
        self.repo = graph_repo
        self.embed_llm = embed_llm

    async def retrieve(self, query: str, embedding: list[float]) -> tuple[str, dict]:
        result = await asyncio.to_thread(self.repo.search_by_embedding, embedding, 10)
        paths = result.get("raw", [])
        context = _deduplicate(_texts_from_paths(paths))
        return context, {
            "strategy": "graph",
            "graph_paths": paths,
            "paths_readable": result.get("readable", [])
        }


class HybridStrategy:
    def __init__(self, vector_strategy: VectorStrategy, graph_strategy: GraphStrategy):
        self.vector = vector_strategy
        self.graph = graph_strategy

    async def retrieve(self, query: str, embedding: list[float]) -> tuple[str, dict]:
        (ctx_v, meta_v), (ctx_g, meta_g) = await asyncio.gather(
            self.vector.retrieve(query, embedding),
            self.graph.retrieve(query, embedding),
        )
        context = _deduplicate(
            _texts_from_paths(meta_g.get("graph_paths", [])) + [ctx_v],
            limit=12
        )
        return context, {
            "strategy": "hybrid",
            **meta_g,
            "vector_sources": meta_v.get("sources", []),
        }


class AskQuestion:
    def __init__(self, vector_repo, graph_repo, embed_llm, generate_llm):
        self.embed_llm = embed_llm
        self.generate_llm = generate_llm

        vector = VectorStrategy(vector_repo)
        graph = GraphStrategy(graph_repo, embed_llm)

        self._strategies = {
            "vector": vector,
            "graph": graph,
            "hybrid": HybridStrategy(vector, graph),
        }

    async def execute(self, query: str, strategy: str) -> dict:
        if strategy not in self._strategies:
            return {"error": f"Strategy inválida. Use: {_VALID_STRATEGIES}"}

        embedding = await _embed(self.embed_llm, query)
        context, meta = await self._strategies[strategy].retrieve(query, embedding)


        if not context:
            return {**meta, "answer": "Nenhum contexto encontrado."}

        answer = await self.generate_llm.generate(_answer_prompt(query, context))
        return {**meta, "answer": answer}
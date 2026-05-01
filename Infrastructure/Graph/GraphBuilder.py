import json
from Infrastructure.Graph.Prompt import PROMPT_BASE


def _parse_graph_json(text: str) -> dict | None:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None


def _build_prompt(file_name: str, text: str) -> str:
    return f"""
{PROMPT_BASE}

DOCUMENTO DE ORIGEM: {file_name}

TEXTO A ANALISAR:
{text}

Retorne APENAS o JSON, sem markdown, sem explicação, sem ```.

JSON:
"""


def _inject_metadata(nodes: list, metadata: dict):
    for node in nodes:
        node["properties"]["chunk_id"] = metadata["chunk_id"]

        if node["type"] == "Trecho":
            node["properties"]["embedding"] = metadata["embedding"]


class GraphBuilder:
    def __init__(self, graph_repository, generate_llm, embed_llm):
        self.graph_repository = graph_repository
        self.generate_llm = generate_llm 
        self.embed_llm = embed_llm        

    async def build(self, text: str, metadata: dict) -> bool:
        chunk_id = metadata.get("chunk_id")
        if not chunk_id:
            raise ValueError(f"chunk_id ausente no metadata: {metadata}")

        try:
            raw = await self.generate_llm.generate(
                _build_prompt(metadata.get("file_name", ""), text)
            )
        except Exception as e:
            print(f"❌ Erro LLM (generate): {e}")
            return False

        graph = _parse_graph_json(raw)

        if not graph:
            print(f"❌ JSON inválido para chunk {chunk_id}:\n{raw[:300]}")
            return False

        if not graph.get("nodes"):
            print("⚠️ Chunk sem conhecimento útil — ignorado")
            return True

        try:
            embedding = await self.embed_llm.embed(text)
            if len(embedding) != 1024:
                raise ValueError(f"Embedding inválido: dimensão {len(embedding)}")

            metadata["embedding"] = embedding

        except Exception as e:
            print(f"❌ Erro ao gerar embedding: {e}")
            return False

        try:
            _inject_metadata(graph["nodes"], metadata)
            self.graph_repository.save_graph(graph)

        except Exception as e:
            print(f"❌ Erro ao salvar grafo: {e}")
            return False

        return True
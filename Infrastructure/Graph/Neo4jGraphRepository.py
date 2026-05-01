from neo4j import GraphDatabase
import os
from dotenv import load_dotenv

load_dotenv()

_TEXT_KEYS = ("texto", "conteudo", "text")


class Neo4jGraphRepository:

    def __init__(self):
        self.driver = GraphDatabase.driver(
            os.getenv("NEO4J_URI"),
            auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))
        )

    def _node_dict(self, node) -> dict:
        return {
            "labels": list(node.labels),
            "properties": {k: v for k, v in dict(node).items() if k != "embedding"}
        }

    def _build_result(self, records) -> dict:
        paths, readable = [], []
        for r in records:
            n, m, rel = r["n"], r["m"], r["r"]
            paths.append({"n": self._node_dict(n), "r": {"type": rel.type}, "m": self._node_dict(m)})
            readable.append(f"{list(n.labels)[0]} -[{rel.type}]-> {list(m.labels)[0]}")
        return {"raw": paths, "readable": readable}

    def save_graph(self, graph_json: dict):
        with self.driver.session() as session:
            session.run("""
                UNWIND $nodes AS n
                CALL apoc.merge.node([n.type], {id: n.id}, n.props) YIELD node
                RETURN node
            """, nodes=[{"id": n["id"], "type": n["type"], "props": n["properties"]} for n in graph_json["nodes"]])

            session.run("""
                UNWIND $rels AS r
                MATCH (a {id: r.source}), (b {id: r.target})
                CALL apoc.merge.relationship(a, r.type, {}, {}, b) YIELD rel
                RETURN rel
            """, rels=graph_json["relationships"])

    def search_by_embedding(self, embedding: list[float], top_k: int = 5) -> dict:
        query = """
        CALL db.index.vector.queryNodes("trecho_embedding", $top_k, $embedding)
        YIELD node, score
        WHERE score > 0.75
        MATCH (node)-[r]-(m)
        RETURN node as n, r, m
        LIMIT $top_k
        """
        with self.driver.session() as session:
            return self._build_result(session.run(query, embedding=embedding, top_k=top_k))

    def get_paths(self, chunk_ids: list[str]) -> dict:
        query = """
        MATCH (t:Trecho)-[r]-(m)
        WHERE t.chunk_id IN $chunk_ids
        RETURN t as n, r, m
        LIMIT 50
        """
        with self.driver.session() as session:
            return self._build_result(session.run(query, chunk_ids=chunk_ids))

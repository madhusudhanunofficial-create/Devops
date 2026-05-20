from __future__ import annotations

import json
import os
from typing import Any

_HSA_RULES: dict[str, Any] | None = None
# When Neo4j is unreachable, avoid repeating slow TCP handshakes on every call.
_NEO4J_UNREACHABLE: bool = False


def _env_truthy(name: str) -> bool:
    v = (os.getenv(name, "") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _neo4j_disabled_for_local_demo() -> bool:
    """In typical local demo (in-memory DB), skip Neo4j entirely — fast demo JSON path."""
    return _env_truthy("DEMO_INMEM_DB") or _env_truthy("PROPCHAIN_SKIP_NEO4J")


def _load_hsa_rules() -> dict[str, Any]:
    global _HSA_RULES
    if _HSA_RULES is not None:
        return _HSA_RULES
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    path = os.path.join(base, "data", "legal", "hsa_rules.json")
    with open(path, "r", encoding="utf-8") as f:
        _HSA_RULES = json.load(f)
    return _HSA_RULES


def _demo_case_path(case_id: str) -> str:
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    return os.path.join(base, "data", "demo_cases", f"{case_id}.json")


class FamilyTreeBuilder:
    def __init__(self) -> None:
        self.hsa_rules = _load_hsa_rules()

    def _neo4j_driver(self):
        global _NEO4J_UNREACHABLE
        if _neo4j_disabled_for_local_demo():
            return None
        if _NEO4J_UNREACHABLE:
            return None
        try:
            from neo4j import GraphDatabase
        except Exception:
            return None
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        pw = os.getenv("NEO4J_PASSWORD", "propchain123")
        driver = None
        try:
            driver = GraphDatabase.driver(
                uri,
                auth=(user, pw),
                connection_timeout=2.0,
                connection_acquisition_timeout=5.0,
            )
            driver.verify_connectivity()
        except Exception:
            _NEO4J_UNREACHABLE = True
            if driver is not None:
                try:
                    driver.close()
                except Exception:
                    pass
            return None
        return driver

    def build_graph(self, documents: list[dict[str, Any]], property_id: str) -> dict[str, Any]:
        """
        Build or merge a property ownership graph in Neo4j.
        Demo fallback: if Neo4j unavailable, return demo tree JSON.
        """
        driver = self._neo4j_driver()
        if driver is None:
            return self.get_demo_tree(self._case_from_property(property_id))

        # Expected document fields:
        # { parties: [{name, gender?, alive?, birth_year?, relation_to_property?}], edges: [{from,to,type}] }
        with driver.session() as session:
            session.run("MERGE (p:Property {property_id: $pid})", pid=property_id)

            for doc in documents or []:
                for person in doc.get("persons", []) or []:
                    session.run(
                        """
                        MERGE (n:Person {name: $name})
                        SET n.gender = COALESCE($gender, n.gender),
                            n.alive = COALESCE($alive, n.alive),
                            n.birth_year = COALESCE($birth_year, n.birth_year),
                            n.relation_to_property = COALESCE($rel, n.relation_to_property)
                        """,
                        name=person.get("name", ""),
                        gender=person.get("gender"),
                        alive=person.get("alive"),
                        birth_year=person.get("birth_year"),
                        rel=person.get("relation_to_property"),
                    )
                for edge in doc.get("edges", []) or []:
                    et = edge.get("type")
                    if et not in {
                        "OWNS",
                        "INHERITED_FROM",
                        "GIFTED_TO",
                        "MARRIED_TO",
                        "PARTITIONED_TO",
                        "SOLD_TO",
                    }:
                        continue
                    session.run(
                        f"""
                        MATCH (a:Person {{name: $from}}), (b:Person {{name: $to}})
                        MERGE (a)-[r:{et}]->(b)
                        """,
                        **{"from": edge.get("from", ""), "to": edge.get("to", "")},
                    )

                # Link owners to property if present
                for owner in doc.get("owners", []) or []:
                    session.run(
                        """
                        MATCH (n:Person {name: $name}), (p:Property {property_id: $pid})
                        MERGE (n)-[:OWNS]->(p)
                        """,
                        name=owner,
                        pid=property_id,
                    )

        driver.close()
        return {"property_id": property_id, "neo4j": "ok"}

    def check_heirship(self, property_id: str) -> dict[str, Any]:
        """
        Applies simplified HSA checks using available graph data.
        Demo fallback: use demo case file.
        """
        driver = self._neo4j_driver()
        if driver is None:
            demo = self.get_demo_tree(self._case_from_property(property_id))
            # Demo case file includes already computed family_tree issues.
            if "family_tree" in demo:
                return demo["family_tree"]
            return {
                "heir_chain": [],
                "missing_consent_signatures": [],
                "undivided_huf_share": False,
                "benami_suspect": False,
                "disputed_partition": False,
                "heirship_risk_level": "LOW",
                "heirship_issues": [],
            }

        # For a working demo, we compute missing consent from a stored list if present.
        # Traverse: Persons who OWNS property, then check if any INHERITED_FROM relationships exist.
        heir_chain: list[str] = []
        missing_signatures: list[str] = []
        undivided_huf_share = False
        benami_suspect = False
        disputed_partition = False
        issues: list[str] = []

        with driver.session() as session:
            owners = session.run(
                """
                MATCH (n:Person)-[:OWNS]->(p:Property {property_id: $pid})
                RETURN n.name as name, COALESCE(n.alive, true) as alive
                """,
                pid=property_id,
            ).data()
            owner_names = [o["name"] for o in owners if o.get("name")]
            for n in owner_names:
                heir_chain.append(n)

            # Heuristic: if a person has INHERITED_FROM, check children/siblings nodes attached via SOLD_TO without MARRIED_TO etc.
            inherited = session.run(
                """
                MATCH (a:Person)-[:INHERITED_FROM]->(b:Person)-[:OWNS]->(p:Property {property_id: $pid})
                RETURN DISTINCT a.name as heir, b.name as from_owner
                """,
                pid=property_id,
            ).data()
            if inherited:
                issues.append("Inheritance path detected; ensure all living Class I heirs have consented to transfer.")

            # Flag partitions as disputed if PARTITIONED_TO exists without clear chain
            part = session.run(
                """
                MATCH (a:Person)-[:PARTITIONED_TO]->(b:Person)
                MATCH (a)-[:OWNS]->(p:Property {property_id: $pid})
                RETURN COUNT(*) as cnt
                """,
                pid=property_id,
            ).single()
            if part and int(part["cnt"]) > 0:
                disputed_partition = True
                issues.append("Partition edges present; verify registered partition deed and all coparceners' shares post-2005.")

        driver.close()

        # Risk scoring for heirship
        if missing_signatures or undivided_huf_share or disputed_partition:
            level = "HIGH"
        elif issues:
            level = "MEDIUM"
        else:
            level = "LOW"

        return {
            "heir_chain": heir_chain,
            "missing_consent_signatures": missing_signatures,
            "undivided_huf_share": undivided_huf_share,
            "benami_suspect": benami_suspect,
            "disputed_partition": disputed_partition,
            "heirship_risk_level": level,
            "heirship_issues": issues,
        }

    def export_d3_json(self, property_id: str) -> dict[str, Any]:
        driver = self._neo4j_driver()
        if driver is None:
            demo = self.get_demo_tree(self._case_from_property(property_id))
            return demo.get("d3_tree") or demo.get("family_tree_d3") or {
                "name": "Demo",
                "status": "alive",
                "color": "green",
                "children": [],
            }

        # Export a simple hierarchy: root is first owner.
        with driver.session() as session:
            owners = session.run(
                """
                MATCH (n:Person)-[:OWNS]->(p:Property {property_id: $pid})
                RETURN n.name as name, COALESCE(n.alive, true) as alive
                ORDER BY n.name
                """,
                pid=property_id,
            ).data()
            root_name = owners[0]["name"] if owners else "Unknown"

            # Scoped to this property only — unbounded Person/Person scan is O(entire DB).
            rels = session.run(
                """
                MATCH (p:Property {property_id: $pid})
                MATCH (anchor:Person)-[:OWNS]->(p)
                WITH p, collect(DISTINCT anchor) AS anchors
                UNWIND anchors AS o
                MATCH (a:Person)-[r:MARRIED_TO|INHERITED_FROM|SOLD_TO|GIFTED_TO|PARTITIONED_TO]->(b:Person)
                WHERE a = o OR b = o OR (a)-[:OWNS]->(p) OR (b)-[:OWNS]->(p)
                RETURN DISTINCT a.name AS a, type(r) AS t, b.name AS b,
                       COALESCE(a.alive, true) AS a_alive, COALESCE(b.alive, true) AS b_alive
                """,
                pid=property_id,
            ).data()

        driver.close()

        children_map: dict[str, list[dict[str, Any]]] = {}
        status_map: dict[str, str] = {}
        for r in rels:
            a = r["a"]
            b = r["b"]
            t = r["t"]
            if not a or not b:
                continue
            status_map[a] = "alive" if r.get("a_alive", True) else "deceased"
            status_map[b] = "alive" if r.get("b_alive", True) else "deceased"
            children_map.setdefault(a, []).append({"name": b, "rel": t})

        def color(status: str) -> str:
            if status == "disputed":
                return "red"
            if status == "deceased":
                return "grey"
            return "green"

        visited: set[str] = set()

        def build(name: str) -> dict[str, Any]:
            if name in visited:
                return {"name": name, "status": "disputed", "color": "red", "children": []}
            visited.add(name)
            st = status_map.get(name, "alive")
            node = {"name": name, "status": st, "color": color(st), "children": []}
            for ch in children_map.get(name, []):
                node["children"].append(build(ch["name"]))
            return node

        return build(root_name)

    def get_demo_tree(self, case_id: str) -> dict[str, Any]:
        path = _demo_case_path(case_id)
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _case_from_property(self, property_id: str) -> str:
        # Map to demo case by heuristics on survey id
        pid = (property_id or "").lower()
        if "124-3" in pid or "124/3" in pid:
            return "case_01_clean"
        if "48-2a" in pid or "48/2a" in pid:
            return "case_02_litigation"
        if "78-1" in pid or "78/1" in pid:
            return "case_03_mortgage"
        if "33-4b" in pid or "33/4b" in pid:
            return "case_04_heirship"
        if "56-7" in pid or "56/7" in pid:
            return "case_05_undervaluation"
        return "case_01_clean"


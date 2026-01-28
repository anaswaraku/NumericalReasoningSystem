"""
Knowledge Store - Manages formula and method nodes from JSONL files
"""
import json
from pathlib import Path
from typing import List, Dict, Optional, Any
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import DATA_DIR, TOPIC_REGISTRY
from src.schema.question import MethodNode


class KnowledgeStore:
    """Manages loading and indexing of knowledge nodes from JSONL files"""
    
    def __init__(self):
        self.nodes: Dict[str, List[MethodNode]] = {}
        self.concepts: Dict[str, List[MethodNode]] = {}
        self.formulas: Dict[str, List[MethodNode]] = {}
        self.examples: Dict[str, List[MethodNode]] = {}
        self._load_all()
    
    def _load_all(self):
        """Load all JSONL files into memory"""
        for topic, info in TOPIC_REGISTRY.items():
            file_path = DATA_DIR / info["file"]
            if file_path.exists():
                self._load_file(topic, file_path)
    
    def _load_file(self, topic: str, file_path: Path):
        """Load a single JSONL file"""
        self.nodes[topic] = []
        self.concepts[topic] = []
        self.formulas[topic] = []
        self.examples[topic] = []
        
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    node = self._parse_node(data, line_num)
                    if node:
                        self.nodes[topic].append(node)
                        
                        # Index by type
                        if node.node_type == "concept":
                            self.concepts[topic].append(node)
                        elif node.node_type == "formula":
                            self.formulas[topic].append(node)
                        elif node.node_type in ["solved_example", "exercise_solution"]:
                            self.examples[topic].append(node)
                            
                except json.JSONDecodeError:
                    continue
    
    def _parse_node(self, data: Dict[str, Any], line_num: int) -> Optional[MethodNode]:
        """Parse a JSON object into a MethodNode"""
        node_type = data.get("type", "")
        
        if node_type == "concept":
            return MethodNode(
                node_id=data.get("id", f"C_{line_num}"),
                node_type="concept",
                chapter=data.get("chapter", ""),
                content=data.get("text", ""),
                description=data.get("section", "")
            )
        elif node_type == "formula":
            return MethodNode(
                node_id=data.get("id", f"F_{line_num}"),
                node_type="formula",
                chapter=data.get("chapter", ""),
                content=data.get("description", ""),
                expression=data.get("expression", "")
            )
        elif node_type == "solved_example":
            return MethodNode(
                node_id=data.get("id", f"Ex_{line_num}"),
                node_type="solved_example",
                chapter=data.get("chapter", ""),
                content=data.get("question", ""),
                solution=data.get("solution", ""),
                final_answer=data.get("final_answer", ""),
                formula_ids=data.get("formula_ids", [])
            )
        elif node_type == "exercise_solution":
            return MethodNode(
                node_id=f"Sol_{data.get('id', line_num)}",
                node_type="exercise_solution",
                chapter=data.get("chapter", ""),
                content="",
                solution=data.get("solution", ""),
                final_answer=data.get("final_answer", ""),
                formula_ids=data.get("formula_ids", [])
            )
        
        return None
    
    def get_concepts(self, topic: str) -> List[MethodNode]:
        """Get all concepts for a topic"""
        return self.concepts.get(topic, [])
    
    def get_formulas(self, topic: str) -> List[MethodNode]:
        """Get all formulas for a topic"""
        return self.formulas.get(topic, [])
    
    def get_examples(self, topic: str, limit: int = 5) -> List[MethodNode]:
        """Get solved examples for a topic"""
        return self.examples.get(topic, [])[:limit]
    
    def get_all_nodes(self, topic: str) -> List[MethodNode]:
        """Get all nodes for a topic"""
        return self.nodes.get(topic, [])
    
    def search_similar(self, topic: str, query: str, limit: int = 3) -> List[MethodNode]:
        """Search for nodes similar to a query using keyword matching"""
        query_words = set(query.lower().split())
        scored_nodes = []
        
        for node in self.examples.get(topic, []):
            content = (node.content or "").lower()
            match_score = sum(1 for word in query_words if word in content)
            if match_score > 0:
                scored_nodes.append((match_score, node))
        
        # Sort by score descending
        scored_nodes.sort(key=lambda x: x[0], reverse=True)
        
        return [node for _, node in scored_nodes[:limit]]


# Global store instance
_store: Optional[KnowledgeStore] = None

def get_store() -> KnowledgeStore:
    """Get or create the global knowledge store"""
    global _store
    if _store is None:
        _store = KnowledgeStore()
    return _store


if __name__ == "__main__":
    # Test the knowledge store
    store = get_store()
    
    for topic in TOPIC_REGISTRY.keys():
        print(f"\n{topic}:")
        print(f"  Concepts: {len(store.get_concepts(topic))}")
        print(f"  Formulas: {len(store.get_formulas(topic))}")
        print(f"  Examples: {len(store.get_examples(topic, limit=100))}")

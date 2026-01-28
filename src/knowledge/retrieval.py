"""
Retrieval Layer - Retrieves relevant method nodes for a classified question
"""
from typing import List, Tuple
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.schema.question import MethodNode
from src.knowledge.store import get_store


class RetrievalLayer:
    """Retrieves relevant knowledge nodes for a question"""
    
    def __init__(self):
        self.store = get_store()
    
    def retrieve(
        self, 
        question: str, 
        topic: str, 
        subtype: str,
        max_concepts: int = 2,
        max_formulas: int = 5,
        max_examples: int = 3
    ) -> Tuple[List[MethodNode], List[MethodNode], List[MethodNode]]:
        """
        Retrieve relevant nodes for a question.
        
        Args:
            question: The question text
            topic: Classified topic
            subtype: Classified subtype
            max_concepts: Max concepts to return
            max_formulas: Max formulas to return
            max_examples: Max examples to return
            
        Returns:
            Tuple of (concepts, formulas, examples)
        """
        # Get concepts (usually just 1-2 main concepts)
        concepts = self.store.get_concepts(topic)[:max_concepts]
        
        # Get relevant formulas
        formulas = self._get_relevant_formulas(topic, question)[:max_formulas]
        
        # Get similar solved examples
        examples = self.store.search_similar(topic, question, limit=max_examples)
        
        # Fallback if no examples found
        if not examples:
            examples = self.store.get_examples(topic, limit=max_examples)
        
        return concepts, formulas, examples
    
    def _get_relevant_formulas(self, topic: str, question: str) -> List[MethodNode]:
        """Get formulas relevant to the question"""
        all_formulas = self.store.get_formulas(topic)
        
        # Score formulas by relevance
        query_words = set(question.lower().split())
        scored = []
        
        for formula in all_formulas:
            expr = (formula.expression or "").lower()
            desc = (formula.description or "").lower()
            combined = expr + " " + desc
            
            # Simple keyword overlap scoring
            score = sum(1 for word in query_words if word in combined and len(word) > 2)
            scored.append((score, formula))
        
        # Sort and return top formulas
        scored.sort(key=lambda x: x[0], reverse=True)
        
        # Return formulas with any match, or top 5 if none match
        matching = [f for s, f in scored if s > 0]
        if matching:
            return matching[:10]
        return [f for _, f in scored[:5]]
    
    def get_all_for_topic(self, topic: str) -> List[MethodNode]:
        """Get all nodes for a topic (for debugging)"""
        return self.store.get_all_nodes(topic)


def retrieve_for_question(question: str, topic: str, subtype: str) -> dict:
    """Convenience function to retrieve knowledge for a question"""
    retriever = RetrievalLayer()
    concepts, formulas, examples = retriever.retrieve(question, topic, subtype)
    
    return {
        "concepts": concepts,
        "formulas": formulas,
        "examples": examples
    }


if __name__ == "__main__":
    # Test retrieval
    retriever = RetrievalLayer()
    
    test_q = "Find the HCF of 24 and 36"
    topic = "H.C.F. and L.C.M. of Numbers"
    
    concepts, formulas, examples = retriever.retrieve(test_q, topic, "hcf_calculation")
    
    print(f"Question: {test_q}")
    print(f"Topic: {topic}")
    print(f"\nConcepts retrieved: {len(concepts)}")
    print(f"Formulas retrieved: {len(formulas)}")
    print(f"Examples retrieved: {len(examples)}")
    
    if examples:
        print("\nFirst example:")
        print(f"  Q: {examples[0].content[:100]}...")

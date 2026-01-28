"""
Question Schema - Unified representation for questions
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


@dataclass
class QuestionSchema:
    """Normalized question representation"""
    raw_text: str
    normalized_text: str = ""
    topic: str = ""
    subtype: str = ""
    extracted_values: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    
    def __post_init__(self):
        if not self.normalized_text:
            self.normalized_text = self._normalize(self.raw_text)
    
    def _normalize(self, text: str) -> str:
        """Clean and normalize question text"""
        # Remove extra whitespace
        text = " ".join(text.split())
        # Standardize common patterns
        text = text.replace("  ", " ")
        return text.strip()


@dataclass  
class MethodNode:
    """Formula/method node from knowledge store"""
    node_id: str
    node_type: str  # concept, formula, solved_example
    chapter: str
    content: str
    expression: Optional[str] = None
    description: Optional[str] = None
    solution: Optional[str] = None
    final_answer: Optional[str] = None
    formula_ids: List[str] = field(default_factory=list)
    
    
@dataclass
class SolutionResult:
    """Result from the solving pipeline"""
    question: str
    topic: str
    subtype: str
    retrieved_nodes: List[MethodNode]
    llm_explanation: str
    llm_answer: str
    verified: bool
    symbolic_result: Optional[str] = None
    confidence: float = 0.0
    trace: Dict[str, Any] = field(default_factory=dict)

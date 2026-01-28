"""
Result Orchestrator - Coordinates the full solving pipeline
"""
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.schema.question import QuestionSchema, SolutionResult, MethodNode
from src.classifier import StructuredClassifier
from src.knowledge import RetrievalLayer
from src.reasoning import LLMReasoningLayer
from src.solver import SymbolicSolver


class Orchestrator:
    """
    Orchestrates the full question-solving pipeline:
    Question → Classify → Retrieve → LLM Reason → Verify → Result
    """
    
    def __init__(self, max_retries: int = 2):
        self.classifier = StructuredClassifier()
        self.retrieval = RetrievalLayer()
        self.llm = LLMReasoningLayer()
        self.solver = SymbolicSolver()
        self.max_retries = max_retries
        self.traces: List[Dict[str, Any]] = []
    
    def solve(self, question: str) -> SolutionResult:
        """
        Solve a question through the full pipeline.
        
        Args:
            question: The question text to solve
            
        Returns:
            SolutionResult with explanation, answer, and verification status
        """
        trace = {
            "timestamp": datetime.now().isoformat(),
            "question": question,
            "steps": []
        }
        
        # Step 1: Create question schema
        q_schema = QuestionSchema(raw_text=question)
        trace["steps"].append({"step": "normalize", "result": q_schema.normalized_text})
        
        # Step 2: Classify
        topic, subtype, class_conf = self.classifier.classify(q_schema.normalized_text)
        q_schema.topic = topic
        q_schema.subtype = subtype
        q_schema.confidence = class_conf
        
        trace["steps"].append({
            "step": "classify",
            "topic": topic,
            "subtype": subtype,
            "confidence": class_conf
        })
        
        # Step 3: Retrieve knowledge
        concepts, formulas, examples = self.retrieval.retrieve(
            question=q_schema.normalized_text,
            topic=topic,
            subtype=subtype
        )
        
        trace["steps"].append({
            "step": "retrieve",
            "concepts_count": len(concepts),
            "formulas_count": len(formulas),
            "examples_count": len(examples)
        })
        
        # Step 4: LLM reasoning
        llm_result = self.llm.generate_solution(
            question=q_schema.normalized_text,
            topic=topic,
            subtype=subtype,
            concepts=concepts,
            formulas=formulas,
            examples=examples
        )
        
        trace["steps"].append({
            "step": "llm_generate",
            "answer": llm_result.get("answer", ""),
            "has_explanation": bool(llm_result.get("explanation"))
        })
        
        # Step 5: Verify with symbolic solver
        verification = self.solver.verify_answer(
            question=q_schema.normalized_text,
            llm_answer=llm_result.get("answer", ""),
            llm_calculation=llm_result.get("calculation", "")
        )
        
        verified = verification.get("verified")
        trace["steps"].append({
            "step": "verify",
            "verified": verified,
            "message": verification.get("message", "")
        })
        
        # Step 6: Handle verification failure (retry if needed)
        if verified == False and self.max_retries > 0:
            trace["steps"].append({"step": "retry_attempt", "retry_count": 1})
            
            # Add verification feedback to retry
            llm_result = self._retry_with_feedback(
                question=q_schema.normalized_text,
                topic=topic,
                subtype=subtype,
                concepts=concepts,
                formulas=formulas,
                examples=examples,
                previous_answer=llm_result.get("answer", ""),
                expected=verification.get("expected"),
                feedback=verification.get("message", "")
            )
            
            # Re-verify
            verification = self.solver.verify_answer(
                question=q_schema.normalized_text,
                llm_answer=llm_result.get("answer", ""),
                llm_calculation=llm_result.get("calculation", "")
            )
            verified = verification.get("verified")
            
            trace["steps"].append({
                "step": "verify_retry",
                "verified": verified,
                "new_answer": llm_result.get("answer", "")
            })
        
        # Build result
        all_nodes = concepts + formulas + examples
        
        result = SolutionResult(
            question=question,
            topic=topic,
            subtype=subtype,
            retrieved_nodes=all_nodes,
            llm_explanation=llm_result.get("explanation", ""),
            llm_answer=llm_result.get("answer", "Unknown"),
            verified=verified if verified is not None else "unverifiable",
            symbolic_result=str(verification.get("expected")) if verification.get("expected") else None,
            confidence=class_conf,
            trace=trace
        )
        
        # Store trace
        self.traces.append(trace)
        
        return result
    
    def _retry_with_feedback(
        self,
        question: str,
        topic: str,
        subtype: str,
        concepts: List[MethodNode],
        formulas: List[MethodNode],
        examples: List[MethodNode],
        previous_answer: str,
        expected: Optional[Any],
        feedback: str
    ) -> Dict[str, Any]:
        """Retry LLM generation with feedback about the error"""
        
        # For now, just regenerate with temperature 0
        # In a more sophisticated system, we'd modify the prompt
        return self.llm.generate_solution(
            question=question + f"\n\nNOTE: Previous answer '{previous_answer}' was incorrect. {feedback}",
            topic=topic,
            subtype=subtype,
            concepts=concepts,
            formulas=formulas,
            examples=examples
        )
    
    def get_traces(self) -> List[Dict[str, Any]]:
        """Get all stored traces"""
        return self.traces
    
    def clear_traces(self):
        """Clear stored traces"""
        self.traces = []


def solve_question(question: str) -> Dict[str, Any]:
    """
    Convenience function to solve a question.
    
    Returns a dictionary with:
    - question: Original question
    - topic: Classified topic
    - answer: Final answer
    - explanation: Step-by-step explanation
    - verified: Verification status
    """
    orchestrator = Orchestrator()
    result = orchestrator.solve(question)
    
    return {
        "question": result.question,
        "topic": result.topic,
        "subtype": result.subtype,
        "answer": result.llm_answer,
        "explanation": result.llm_explanation,
        "verified": result.verified,
        "confidence": result.confidence
    }


if __name__ == "__main__":
    # Test the orchestrator
    orchestrator = Orchestrator()
    
    test_questions = [
        "What is the HCF of 24 and 36?",
        "Find the LCM of 12 and 18.",
        "What is the remainder when 47 is divided by 7?",
        "Is 144 divisible by 12?",
    ]
    
    print("=" * 60)
    print("QUESTION SOLVING PIPELINE TEST")
    print("=" * 60)
    
    for q in test_questions:
        print(f"\nQuestion: {q}")
        print("-" * 40)
        
        result = orchestrator.solve(q)
        
        print(f"Topic: {result.topic}")
        print(f"Subtype: {result.subtype}")
        print(f"Answer: {result.llm_answer}")
        print(f"Verified: {result.verified}")
        print(f"Explanation: {result.llm_explanation[:200]}..." if result.llm_explanation else "No explanation")
        print()

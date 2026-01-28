"""
LLM Reasoning Layer - Uses Groq API to assemble explanations
"""
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import GROQ_API_KEY, GROQ_MODEL
from src.schema.question import MethodNode, SolutionResult

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    print("Warning: groq package not installed. Run: pip install groq")


class LLMReasoningLayer:
    """Uses Groq LLM to generate explanations based on retrieved knowledge"""
    
    def __init__(self):
        self.api_key = GROQ_API_KEY
        self.model = GROQ_MODEL
        if GROQ_AVAILABLE:
            self.client = Groq(api_key=self.api_key)
        else:
            self.client = None
    
    def generate_solution(
        self,
        question: str,
        topic: str,
        subtype: str,
        concepts: List[MethodNode],
        formulas: List[MethodNode],
        examples: List[MethodNode]
    ) -> Dict[str, Any]:
        """
        Generate a solution explanation using retrieved knowledge.
        
        Args:
            question: The question to solve
            topic: Classified topic
            subtype: Classified subtype
            concepts: Retrieved concept nodes
            formulas: Retrieved formula nodes
            examples: Retrieved example nodes
            
        Returns:
            Dict with explanation, answer, and solving steps
        """
        if not self.client:
            return self._fallback_solution(question, concepts, formulas, examples)
        
        # Build the prompt
        prompt = self._build_prompt(question, topic, concepts, formulas, examples)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": self._get_system_prompt()
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content
            return self._parse_response(content)
            
        except Exception as e:
            return {
                "explanation": f"Error generating solution: {str(e)}",
                "answer": "Error",
                "steps": [],
                "error": str(e)
            }
    
    def _get_system_prompt(self) -> str:
        return """You are an expert math tutor solving quantitative aptitude problems.

Your task:
1. Use ONLY the provided concepts, formulas, and examples to solve the problem
2. Show step-by-step working
3. Clearly state the final answer

Output format (use exactly this structure):
EXPLANATION:
[Step-by-step explanation using the retrieved formulas and methods]

CALCULATION:
[Show the actual calculation steps]

ANSWER: [The final numerical answer]

FORMULA_USED: [Name/ID of the formula used, or "None" if basic arithmetic]

Rules:
- Do not invent formulas not provided in the context
- Be precise with calculations
- If the problem cannot be solved with the given information, say so
- Always provide a clear final answer"""

    def _build_prompt(
        self,
        question: str,
        topic: str,
        concepts: List[MethodNode],
        formulas: List[MethodNode],
        examples: List[MethodNode]
    ) -> str:
        """Build the prompt with retrieved context"""
        
        prompt_parts = [
            f"TOPIC: {topic}",
            f"\nQUESTION: {question}",
            "\n---\nAVAILABLE KNOWLEDGE:\n"
        ]
        
        # Add concepts
        if concepts:
            prompt_parts.append("CONCEPTS:")
            for c in concepts[:1]:  # Limit to avoid token overflow
                text = (c.content or "")[:1000]  # Truncate long concepts
                prompt_parts.append(f"- {text[:500]}...")
        
        # Add formulas
        if formulas:
            prompt_parts.append("\nFORMULAS:")
            for f in formulas[:8]:
                expr = f.expression or ""
                prompt_parts.append(f"- {f.node_id}: {expr}")
        
        # Add similar examples
        if examples:
            prompt_parts.append("\nSIMILAR SOLVED EXAMPLES:")
            for ex in examples[:2]:
                q = (ex.content or "")[:200]
                sol = (ex.solution or "")[:300]
                ans = ex.final_answer or ""
                prompt_parts.append(f"\nExample: {q}")
                prompt_parts.append(f"Solution: {sol}")
                prompt_parts.append(f"Answer: {ans}")
        
        prompt_parts.append("\n---\nNow solve the given question using the above knowledge.")
        
        return "\n".join(prompt_parts)
    
    def _parse_response(self, content: str) -> Dict[str, Any]:
        """Parse the LLM response into structured output"""
        result = {
            "explanation": "",
            "calculation": "",
            "answer": "",
            "formula_used": "",
            "raw_response": content
        }
        
        lines = content.split("\n")
        current_section = None
        section_content = []
        
        for line in lines:
            line_upper = line.strip().upper()
            
            if line_upper.startswith("EXPLANATION:"):
                if current_section:
                    result[current_section] = "\n".join(section_content).strip()
                current_section = "explanation"
                section_content = [line.split(":", 1)[1].strip() if ":" in line else ""]
            elif line_upper.startswith("CALCULATION:"):
                if current_section:
                    result[current_section] = "\n".join(section_content).strip()
                current_section = "calculation"
                section_content = [line.split(":", 1)[1].strip() if ":" in line else ""]
            elif line_upper.startswith("ANSWER:"):
                if current_section:
                    result[current_section] = "\n".join(section_content).strip()
                answer_text = line.split(":", 1)[1].strip() if ":" in line else ""
                result["answer"] = answer_text
                current_section = None
            elif line_upper.startswith("FORMULA_USED:"):
                formula = line.split(":", 1)[1].strip() if ":" in line else ""
                result["formula_used"] = formula
            elif current_section:
                section_content.append(line)
        
        # Finalize last section
        if current_section and section_content:
            result[current_section] = "\n".join(section_content).strip()
        
        # If no structured output, use raw response
        if not result["answer"] and not result["explanation"]:
            result["explanation"] = content
            # Try to extract answer from common patterns
            import re
            answer_patterns = [
                r"answer\s*(?:is|=)\s*[:\s]*([0-9.,/\-+]+)",
                r"=\s*([0-9.,]+)\s*$",
                r"∴\s*.*?=\s*([0-9.,]+)"
            ]
            for pattern in answer_patterns:
                match = re.search(pattern, content, re.IGNORECASE | re.MULTILINE)
                if match:
                    result["answer"] = match.group(1)
                    break
        
        return result
    
    def _fallback_solution(
        self,
        question: str,
        concepts: List[MethodNode],
        formulas: List[MethodNode],
        examples: List[MethodNode]
    ) -> Dict[str, Any]:
        """Fallback when Groq is not available"""
        
        # Try to match with similar examples
        if examples:
            best_example = examples[0]
            return {
                "explanation": f"Based on similar example: {best_example.content[:200]}",
                "calculation": best_example.solution or "See similar example",
                "answer": best_example.final_answer or "Refer to example",
                "formula_used": ", ".join(best_example.formula_ids) if best_example.formula_ids else "N/A",
                "note": "Fallback mode - Groq API not available"
            }
        
        return {
            "explanation": "Could not generate solution - no Groq API and no similar examples",
            "answer": "Unknown",
            "error": "Groq package not installed"
        }


def generate_solution(question: str, topic: str, subtype: str, knowledge: dict) -> Dict[str, Any]:
    """Convenience function to generate a solution"""
    llm = LLMReasoningLayer()
    return llm.generate_solution(
        question=question,
        topic=topic,
        subtype=subtype,
        concepts=knowledge.get("concepts", []),
        formulas=knowledge.get("formulas", []),
        examples=knowledge.get("examples", [])
    )


if __name__ == "__main__":
    # Test the LLM layer
    print("Testing LLM Reasoning Layer...")
    print(f"Groq available: {GROQ_AVAILABLE}")
    
    if GROQ_AVAILABLE:
        llm = LLMReasoningLayer()
        
        # Simple test
        result = llm.generate_solution(
            question="What is the HCF of 24 and 36?",
            topic="H.C.F. and L.C.M. of Numbers",
            subtype="hcf_calculation",
            concepts=[],
            formulas=[],
            examples=[]
        )
        
        print("\nResult:")
        print(f"Answer: {result.get('answer')}")
        print(f"Explanation: {result.get('explanation', '')[:200]}...")

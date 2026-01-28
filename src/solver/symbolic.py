"""
Symbolic Solver - Verifies mathematical results using SymPy
"""
import re
from typing import Dict, Any, Optional, Tuple
from fractions import Fraction
import math


class SymbolicSolver:
    """Verifies mathematical calculations and expressions"""
    
    def __init__(self):
        self.sympy_available = False
        try:
            import sympy
            self.sympy = sympy
            self.sympy_available = True
        except ImportError:
            pass
    
    def verify_answer(
        self,
        question: str,
        llm_answer: str,
        llm_calculation: str = ""
    ) -> Dict[str, Any]:
        """
        Verify an LLM-generated answer.
        
        Args:
            question: Original question
            llm_answer: Answer from LLM
            llm_calculation: Calculation steps from LLM
            
        Returns:
            Dict with verified, expected, and message
        """
        # Try to extract a computable expression from the question
        problem_type = self._detect_problem_type(question)
        
        try:
            if problem_type == "hcf":
                return self._verify_hcf(question, llm_answer)
            elif problem_type == "lcm":
                return self._verify_lcm(question, llm_answer)
            elif problem_type == "arithmetic":
                return self._verify_arithmetic(question, llm_answer)
            elif problem_type == "divisibility":
                return self._verify_divisibility(question, llm_answer)
            elif problem_type == "remainder":
                return self._verify_remainder(question, llm_answer)
            else:
                # Generic verification - check if answer is a valid number
                return self._verify_basic(llm_answer)
                
        except Exception as e:
            return {
                "verified": None,
                "expected": None,
                "message": f"Verification error: {str(e)}",
                "error": str(e)
            }
    
    def _detect_problem_type(self, question: str) -> str:
        """Detect the type of math problem"""
        q_lower = question.lower()
        
        if "hcf" in q_lower or "highest common factor" in q_lower or "gcd" in q_lower:
            return "hcf"
        elif "lcm" in q_lower or "least common multiple" in q_lower:
            return "lcm"
        elif "remainder" in q_lower or "when divided" in q_lower:
            return "remainder"
        elif "divisible by" in q_lower:
            return "divisibility"
        elif any(op in q_lower for op in ["+", "-", "×", "÷", "add", "subtract", "multiply", "divide", "sum", "difference"]):
            return "arithmetic"
        
        return "unknown"
    
    def _extract_numbers(self, text: str) -> list:
        """Extract all numbers from text"""
        # Match integers and decimals
        numbers = re.findall(r'\b\d+\.?\d*\b', text)
        return [float(n) if '.' in n else int(n) for n in numbers]
    
    def _verify_hcf(self, question: str, llm_answer: str) -> Dict[str, Any]:
        """Verify HCF calculation"""
        numbers = self._extract_numbers(question)
        
        if len(numbers) < 2:
            return {"verified": None, "message": "Could not extract numbers for HCF"}
        
        # Calculate HCF
        expected = numbers[0]
        for n in numbers[1:]:
            expected = math.gcd(int(expected), int(n))
        
        # Parse LLM answer
        answer_numbers = self._extract_numbers(llm_answer)
        if not answer_numbers:
            return {"verified": False, "expected": expected, "message": "No numeric answer found"}
        
        llm_value = int(answer_numbers[0])
        verified = (llm_value == expected)
        
        return {
            "verified": verified,
            "expected": expected,
            "llm_value": llm_value,
            "message": "Correct!" if verified else f"Expected {expected}, got {llm_value}"
        }
    
    def _verify_lcm(self, question: str, llm_answer: str) -> Dict[str, Any]:
        """Verify LCM calculation"""
        numbers = self._extract_numbers(question)
        
        if len(numbers) < 2:
            return {"verified": None, "message": "Could not extract numbers for LCM"}
        
        # Calculate LCM
        def lcm(a, b):
            return abs(a * b) // math.gcd(int(a), int(b))
        
        expected = int(numbers[0])
        for n in numbers[1:]:
            expected = lcm(expected, int(n))
        
        # Parse LLM answer
        answer_numbers = self._extract_numbers(llm_answer)
        if not answer_numbers:
            return {"verified": False, "expected": expected, "message": "No numeric answer found"}
        
        llm_value = int(answer_numbers[0])
        verified = (llm_value == expected)
        
        return {
            "verified": verified,
            "expected": expected,
            "llm_value": llm_value,
            "message": "Correct!" if verified else f"Expected {expected}, got {llm_value}"
        }
    
    def _verify_remainder(self, question: str, llm_answer: str) -> Dict[str, Any]:
        """Verify remainder calculation"""
        # Try to find "X divided by Y" pattern
        patterns = [
            r"(\d+)\s*(?:is\s+)?divided\s+by\s+(\d+)",
            r"(\d+)\s*[÷/]\s*(\d+)",
            r"(?:divide|dividing)\s+(\d+)\s+by\s+(\d+)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, question, re.IGNORECASE)
            if match:
                dividend = int(match.group(1))
                divisor = int(match.group(2))
                expected = dividend % divisor
                
                answer_numbers = self._extract_numbers(llm_answer)
                if answer_numbers:
                    llm_value = int(answer_numbers[0])
                    verified = (llm_value == expected)
                    return {
                        "verified": verified,
                        "expected": expected,
                        "llm_value": llm_value,
                        "message": "Correct!" if verified else f"Expected {expected}, got {llm_value}"
                    }
        
        return {"verified": None, "message": "Could not parse remainder problem"}
    
    def _verify_divisibility(self, question: str, llm_answer: str) -> Dict[str, Any]:
        """Verify divisibility checks"""
        # This is more complex - often involves checking which number is divisible
        # For now, just validate the answer is reasonable
        return self._verify_basic(llm_answer)
    
    def _verify_arithmetic(self, question: str, llm_answer: str) -> Dict[str, Any]:
        """Verify basic arithmetic"""
        # Try to evaluate simple expressions if sympy is available
        if self.sympy_available:
            try:
                # Look for expressions like "25 + 36" or "5 × 7"
                expr_text = question.replace("×", "*").replace("÷", "/")
                # Extract potential expression
                match = re.search(r'[\d\s+\-*/\(\)]+', expr_text)
                if match:
                    expr = match.group().strip()
                    if expr and any(op in expr for op in ['+', '-', '*', '/']):
                        expected = eval(expr)  # Safe for simple math
                        
                        answer_numbers = self._extract_numbers(llm_answer)
                        if answer_numbers:
                            llm_value = answer_numbers[0]
                            verified = abs(llm_value - expected) < 0.001
                            return {
                                "verified": verified,
                                "expected": expected,
                                "llm_value": llm_value,
                                "message": "Correct!" if verified else f"Expected {expected}, got {llm_value}"
                            }
            except:
                pass
        
        return self._verify_basic(llm_answer)
    
    def _verify_basic(self, llm_answer: str) -> Dict[str, Any]:
        """Basic verification - check if answer contains a valid number"""
        numbers = self._extract_numbers(llm_answer)
        
        if numbers:
            return {
                "verified": None,  # Cannot verify without expected value
                "message": f"Answer appears to be: {numbers[0]}",
                "extracted_value": numbers[0]
            }
        
        return {
            "verified": None,
            "message": "Could not extract numeric answer for verification"
        }


def verify_solution(question: str, answer: str, calculation: str = "") -> Dict[str, Any]:
    """Convenience function to verify a solution"""
    solver = SymbolicSolver()
    return solver.verify_answer(question, answer, calculation)


if __name__ == "__main__":
    # Test the solver
    solver = SymbolicSolver()
    
    tests = [
        ("What is the HCF of 24 and 36?", "12"),
        ("What is the LCM of 4 and 6?", "12"),
        ("Find the remainder when 17 is divided by 5", "2"),
        ("What is 25 + 36?", "61"),
    ]
    
    for question, answer in tests:
        result = solver.verify_answer(question, answer)
        status = "✓" if result.get("verified") else "✗" if result.get("verified") == False else "?"
        print(f"{status} Q: {question}")
        print(f"  Answer: {answer} | {result.get('message')}")
        print()

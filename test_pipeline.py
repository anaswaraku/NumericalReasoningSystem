"""
Test script for the Question Solving Pipeline
"""
import sys
sys.path.insert(0, '.')

from src.orchestrator import solve_question
from src.classifier import classify_question
from src.knowledge import get_store
from src.solver import verify_solution


def test_classifier():
    """Test the classifier"""
    print("\n" + "="*60)
    print("TEST: Classifier")
    print("="*60)
    
    test_cases = [
        ("What is the HCF of 24 and 36?", "H.C.F. and L.C.M."),
        ("Find the remainder when 17 is divided by 5", "Number Systems"),
        ("Convert 0.75 to a fraction", "Decimal Fractions"),
        ("Which number is divisible by 11?", "Number Systems"),
    ]
    
    passed = 0
    for question, expected_topic_part in test_cases:
        topic, subtype, conf = classify_question(question)
        match = expected_topic_part.lower() in topic.lower()
        status = "✓" if match else "✗"
        print(f"{status} {question[:40]}...")
        print(f"   → {topic} ({subtype}) [conf: {conf:.2f}]")
        if match:
            passed += 1
    
    print(f"\nPassed: {passed}/{len(test_cases)}")
    return passed == len(test_cases)


def test_knowledge_store():
    """Test the knowledge store"""
    print("\n" + "="*60)
    print("TEST: Knowledge Store")
    print("="*60)
    
    store = get_store()
    
    topics = ["Number Systems", "H.C.F. and L.C.M. of Numbers", "Decimal Fractions"]
    all_loaded = True
    
    for topic in topics:
        concepts = len(store.get_concepts(topic))
        formulas = len(store.get_formulas(topic))
        examples = len(store.get_examples(topic, limit=1000))
        
        loaded = concepts > 0 or formulas > 0 or examples > 0
        status = "✓" if loaded else "✗"
        print(f"{status} {topic}: {concepts} concepts, {formulas} formulas, {examples} examples")
        
        if not loaded:
            all_loaded = False
    
    return all_loaded


def test_solver():
    """Test the symbolic solver"""
    print("\n" + "="*60)
    print("TEST: Symbolic Solver")
    print("="*60)
    
    test_cases = [
        ("What is the HCF of 24 and 36?", "12", True),
        ("What is the LCM of 4 and 6?", "12", True),
        ("Find the remainder when 17 is divided by 5", "2", True),
        ("What is the HCF of 24 and 36?", "6", False),  # Wrong answer
    ]
    
    passed = 0
    for question, answer, expected_result in test_cases:
        result = verify_solution(question, answer)
        verified = result.get("verified")
        match = verified == expected_result
        status = "✓" if match else "✗"
        print(f"{status} Answer '{answer}' for '{question[:30]}...'")
        print(f"   → Verified: {verified} (expected: {expected_result})")
        if match:
            passed += 1
    
    print(f"\nPassed: {passed}/{len(test_cases)}")
    return passed == len(test_cases)


def test_full_pipeline():
    """Test the full pipeline"""
    print("\n" + "="*60)
    print("TEST: Full Pipeline (with Groq LLM)")
    print("="*60)
    
    test_cases = [
        ("What is the HCF of 24 and 36?", "12"),
        ("Find the LCM of 12 and 18", "36"),
        ("What is the remainder when 47 is divided by 7?", "5"),
    ]
    
    passed = 0
    for question, expected in test_cases:
        print(f"\nQ: {question}")
        result = solve_question(question)
        
        answer = result.get("answer", "")
        verified = result.get("verified")
        
        # Check if expected value is in the answer
        correct = expected in answer or str(verified) == "True"
        status = "✓" if correct else "✗"
        
        print(f"   Answer: {answer}")
        print(f"   Verified: {verified}")
        print(f"   {status} {'PASS' if correct else 'FAIL'}")
        
        if correct:
            passed += 1
    
    print(f"\nPassed: {passed}/{len(test_cases)}")
    return passed == len(test_cases)


def main():
    print("\n" + "="*60)
    print("QUESTION SOLVING PIPELINE - TEST SUITE")
    print("="*60)
    
    results = []
    
    # Run tests
    results.append(("Classifier", test_classifier()))
    results.append(("Knowledge Store", test_knowledge_store()))
    results.append(("Symbolic Solver", test_solver()))
    results.append(("Full Pipeline", test_full_pipeline()))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    all_passed = True
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status} - {name}")
        if not passed:
            all_passed = False
    
    print("\n" + ("All tests passed!" if all_passed else "Some tests failed."))
    return 0 if all_passed else 1


if __name__ == "__main__":
    exit(main())

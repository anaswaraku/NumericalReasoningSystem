"""
Structured Classifier - Classifies questions into topic and subtype
"""
import re
from typing import Tuple, Dict, List
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import TOPIC_KEYWORDS, SUBTYPE_KEYWORDS, TOPIC_REGISTRY


class StructuredClassifier:
    """Classifies questions into topic and subtype using keyword matching"""
    
    def __init__(self):
        self.topic_keywords = TOPIC_KEYWORDS
        self.subtype_keywords = SUBTYPE_KEYWORDS
        self.topic_registry = TOPIC_REGISTRY
        
    def classify(self, question_text: str) -> Tuple[str, str, float]:
        """
        Classify a question into topic and subtype.
        
        Args:
            question_text: The question to classify
            
        Returns:
            Tuple of (topic, subtype, confidence)
        """
        text_lower = question_text.lower()
        
        # Score each topic
        topic_scores: Dict[str, int] = {}
        for topic, keywords in self.topic_keywords.items():
            score = sum(1 for kw in keywords if kw.lower() in text_lower)
            if score > 0:
                topic_scores[topic] = score
        
        # Get best topic
        if not topic_scores:
            return "Number Systems", "word_problems", 0.3  # Default
            
        best_topic = max(topic_scores, key=topic_scores.get)
        topic_confidence = min(topic_scores[best_topic] / 5, 1.0)
        
        # Get subtype based on topic
        subtype, subtype_conf = self._classify_subtype(text_lower, best_topic)
        
        # Combined confidence
        confidence = (topic_confidence + subtype_conf) / 2
        
        return best_topic, subtype, confidence
    
    def _classify_subtype(self, text_lower: str, topic: str) -> Tuple[str, float]:
        """Classify into subtype based on topic"""
        # Get valid subtypes for this topic
        valid_subtypes = self.topic_registry.get(topic, {}).get("subtypes", [])
        
        if not valid_subtypes:
            return "general", 0.5
            
        # Score subtypes
        subtype_scores: Dict[str, int] = {}
        for subtype in valid_subtypes:
            keywords = self.subtype_keywords.get(subtype, [])
            score = sum(1 for kw in keywords if kw.lower() in text_lower)
            if score > 0:
                subtype_scores[subtype] = score
        
        if not subtype_scores:
            return valid_subtypes[0], 0.4  # Default to first
            
        best_subtype = max(subtype_scores, key=subtype_scores.get)
        confidence = min(subtype_scores[best_subtype] / 3, 1.0)
        
        return best_subtype, confidence
    
    def get_topic_file(self, topic: str) -> str:
        """Get the JSONL file for a topic"""
        return self.topic_registry.get(topic, {}).get("file", "chapter1.jsonl")


def classify_question(question: str) -> Tuple[str, str, float]:
    """Convenience function to classify a question"""
    classifier = StructuredClassifier()
    return classifier.classify(question)


if __name__ == "__main__":
    # Test the classifier
    test_questions = [
        "What is the HCF of 24 and 36?",
        "Find the remainder when 17 is divided by 5",
        "Which number is divisible by 3?",
        "Convert 0.75 to a fraction",
        "What is the unit digit of 7^123?"
    ]
    
    classifier = StructuredClassifier()
    for q in test_questions:
        topic, subtype, conf = classifier.classify(q)
        print(f"Q: {q}")
        print(f"   Topic: {topic}, Subtype: {subtype}, Confidence: {conf:.2f}")
        print()

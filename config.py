"""
Configuration for the Question-Solving Framework
"""
import os
from pathlib import Path
from apikey import api

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "output"
KNOWLEDGE_DIR = BASE_DIR / "data"

# Groq API Configuration
GROQ_API_KEY = api
GROQ_MODEL = "llama-3.3-70b-versatile"

# Topic Registry - Maps chapters to topics
TOPIC_REGISTRY = {
    "Number Systems": {
        "subtypes": ["divisibility", "prime_numbers", "factorization", "remainders", "unit_digit", "word_problems"],
        "file": "chapter1.jsonl"
    },
    "H.C.F. and L.C.M. of Numbers": {
        "subtypes": ["hcf_calculation", "lcm_calculation", "applications", "word_problems"],
        "file": "chapter2.jsonl"
    },
    "Decimal Fractions": {
        "subtypes": ["conversion", "operations", "recurring_decimals", "simplification"],
        "file": "chapter3.jsonl"
    }
}

# Keywords for topic classification
TOPIC_KEYWORDS = {
    "Number Systems": [
        "prime", "composite", "even", "odd", "divisible", "factor", "multiple",
        "remainder", "quotient", "digit", "unit", "ten", "place value", "natural number",
        "whole number", "integer", "divisibility"
    ],
    "H.C.F. and L.C.M. of Numbers": [
        "hcf", "lcm", "highest common factor", "least common multiple", "gcd",
        "greatest common divisor", "common factor", "common multiple"
    ],
    "Decimal Fractions": [
        "decimal", "fraction", "recurring", "terminating", "point", "0.",
        "convert", "express as decimal", "express as fraction"
    ]
}

# Subtype keywords for finer classification
SUBTYPE_KEYWORDS = {
    "divisibility": ["divisible by", "divisibility", "test for", "divides"],
    "prime_numbers": ["prime", "composite", "twin prime", "co-prime"],
    "factorization": ["factor", "factorize", "prime factorization"],
    "remainders": ["remainder", "when divided", "leaves remainder"],
    "unit_digit": ["unit digit", "unit's digit", "last digit", "ones digit"],
    "word_problems": ["find the number", "what number", "a number"],
    "hcf_calculation": ["hcf", "highest common factor", "gcd"],
    "lcm_calculation": ["lcm", "least common multiple"],
    "applications": ["maximum", "minimum", "largest", "smallest", "tiles", "bells"],
    "conversion": ["convert", "express as", "in decimal", "in fraction"],
    "operations": ["add", "subtract", "multiply", "divide", "sum", "difference"],
    "recurring_decimals": ["recurring", "repeating", "bar notation"],
    "simplification": ["simplify", "reduce", "lowest terms"]
}

"""
Main API Entry Point - FastAPI application for question solving
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.orchestrator import Orchestrator, solve_question
from src.classifier import StructuredClassifier
from src.knowledge import get_store
from config import TOPIC_REGISTRY

# Create FastAPI app
app = FastAPI(
    title="Question Solving API",
    description="Modular question-solving framework with classification, retrieval, LLM reasoning, and verification",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global orchestrator instance
orchestrator = Orchestrator()


# Request/Response models
class QuestionRequest(BaseModel):
    question: str
    include_trace: bool = False


class SolutionResponse(BaseModel):
    question: str
    topic: str
    subtype: str
    answer: str
    explanation: str
    verified: Any  # Can be True, False, None, or "unverifiable"
    confidence: float
    trace: Optional[Dict[str, Any]] = None


class TopicInfo(BaseModel):
    topic: str
    subtypes: List[str]
    data_file: str


class HealthResponse(BaseModel):
    status: str
    topics_loaded: int
    knowledge_store_ready: bool


# Endpoints
@app.get("/", tags=["General"])
async def root():
    """API root - returns basic info"""
    return {
        "name": "Question Solving API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthResponse, tags=["General"])
async def health_check():
    """Check API health status"""
    try:
        store = get_store()
        topics_count = len(TOPIC_REGISTRY)
        return HealthResponse(
            status="healthy",
            topics_loaded=topics_count,
            knowledge_store_ready=True
        )
    except Exception as e:
        return HealthResponse(
            status="unhealthy",
            topics_loaded=0,
            knowledge_store_ready=False
        )


@app.get("/topics", response_model=List[TopicInfo], tags=["Knowledge"])
async def list_topics():
    """List all available topics and their subtypes"""
    topics = []
    for topic, info in TOPIC_REGISTRY.items():
        topics.append(TopicInfo(
            topic=topic,
            subtypes=info.get("subtypes", []),
            data_file=info.get("file", "")
        ))
    return topics


@app.post("/solve", response_model=SolutionResponse, tags=["Solving"])
async def solve(request: QuestionRequest):
    """
    Solve a question using the full pipeline:
    1. Classify into topic + subtype
    2. Retrieve relevant formulas and examples
    3. Generate explanation with LLM
    4. Verify answer with symbolic solver
    """
    try:
        result = orchestrator.solve(request.question)
        
        response = SolutionResponse(
            question=result.question,
            topic=result.topic,
            subtype=result.subtype,
            answer=result.llm_answer,
            explanation=result.llm_explanation,
            verified=result.verified,
            confidence=result.confidence,
            trace=result.trace if request.include_trace else None
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/classify", tags=["Classification"])
async def classify_only(request: QuestionRequest):
    """Classify a question without solving it"""
    classifier = StructuredClassifier()
    topic, subtype, confidence = classifier.classify(request.question)
    
    return {
        "question": request.question,
        "topic": topic,
        "subtype": subtype,
        "confidence": confidence
    }


@app.get("/knowledge/{topic}", tags=["Knowledge"])
async def get_topic_knowledge(topic: str, limit: int = 10):
    """Get knowledge nodes for a specific topic"""
    store = get_store()
    
    # Normalize topic name
    topic_key = None
    for t in TOPIC_REGISTRY.keys():
        if t.lower() == topic.lower() or topic.lower() in t.lower():
            topic_key = t
            break
    
    if not topic_key:
        raise HTTPException(status_code=404, detail=f"Topic '{topic}' not found")
    
    return {
        "topic": topic_key,
        "concepts": len(store.get_concepts(topic_key)),
        "formulas": len(store.get_formulas(topic_key)),
        "examples": len(store.get_examples(topic_key, limit=100)),
        "sample_formulas": [
            {"id": f.node_id, "expression": f.expression}
            for f in store.get_formulas(topic_key)[:limit]
        ]
    }


# CLI interface for testing
def main():
    """Run interactive CLI for testing"""
    print("=" * 60)
    print("QUESTION SOLVING SYSTEM - Interactive Mode")
    print("=" * 60)
    print("Enter questions to solve. Type 'quit' to exit.\n")
    
    while True:
        try:
            question = input("\nQuestion: ").strip()
            
            if question.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if not question:
                continue
            
            print("\nProcessing...")
            result = solve_question(question)
            
            print(f"\n{'='*40}")
            print(f"Topic: {result['topic']} ({result['subtype']})")
            print(f"Confidence: {result['confidence']:.2f}")
            print(f"\nAnswer: {result['answer']}")
            print(f"Verified: {result['verified']}")
            print(f"\nExplanation:\n{result['explanation']}")
            print(f"{'='*40}")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Question Solving API")
    parser.add_argument("--serve", action="store_true", help="Run as web server")
    parser.add_argument("--port", type=int, default=8000, help="Server port")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Server host")
    
    args = parser.parse_args()
    
    if args.serve:
        import uvicorn
        print(f"Starting server at http://{args.host}:{args.port}")
        print(f"API docs at http://{args.host}:{args.port}/docs")
        uvicorn.run(app, host=args.host, port=args.port)
    else:
        main()

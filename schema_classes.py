@dataclass
class Concept:
    type: str
    chapter: str
    section: str
    id: str
    text: str

@dataclass
class Formula:
    type: str
    chapter: str
    id: str
    expression: str
    description: str

@dataclass
class SolvedExample:
    type: str
    chapter: str
    id: str
    question: str
    solution: str
    final_answer: str
    formula_ids: list

@dataclass
class ExerciseQuestion:
    type: str
    chapter: str
    id: int
    question: str

@dataclass
class ExerciseSolution:
    type: str
    chapter: str
    id: int
    solution: str
    final_answer: str
    formula_ids: list

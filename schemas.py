from pydantic import BaseModel, Field


class Expert1Output(BaseModel):
    primary_answer: str = Field(default="", description="Full answer")
    assumptions: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0, le=1)

    def to_prompt_string(self) -> str:
        parts = [f"PRIMARY_ANSWER:\n{self.primary_answer}"]
        if self.assumptions:
            parts.append("ASSUMPTIONS:\n" + "\n".join(f"- {a}" for a in self.assumptions))
        parts.append(f"CONFIDENCE:\n{self.confidence}")
        return "\n\n".join(parts)


class Expert2Output(BaseModel):
    edge_cases: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    alternative_approaches: list[str] = Field(default_factory=list)
    risk_level: str = Field(default="")
    raw_analysis: str = Field(default="")

    def to_prompt_string(self) -> str:
        if self.raw_analysis and not any([self.edge_cases, self.limitations, self.alternative_approaches, self.risk_level]):
            return self.raw_analysis
        parts = []
        if self.edge_cases:
            parts.append("EDGE_CASES:\n" + "\n".join(f"- {e}" for e in self.edge_cases))
        if self.limitations:
            parts.append("LIMITATIONS:\n" + "\n".join(f"- {l}" for l in self.limitations))
        if self.alternative_approaches:
            parts.append("ALTERNATIVE_APPROACHES:\n" + "\n".join(f"- {a}" for a in self.alternative_approaches))
        if self.risk_level:
            parts.append(f"RISK_LEVEL:\n{self.risk_level}")
        return "\n\n".join(parts) if parts else "(none)"


class Critic1Output(BaseModel):
    correctness_issues: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    technical_errors: list[str] = Field(default_factory=list)
    verdict: str = Field(default="")
    raw_evaluation: str = Field(default="")

    def to_prompt_string(self) -> str:
        if self.raw_evaluation and not any([self.correctness_issues, self.unsupported_claims, self.technical_errors, self.verdict]):
            return self.raw_evaluation
        parts = []
        if self.correctness_issues:
            parts.append("CORRECTNESS_ISSUES:\n" + "\n".join(f"- {c}" for c in self.correctness_issues))
        if self.unsupported_claims:
            parts.append("UNSUPPORTED_CLAIMS:\n" + "\n".join(f"- {u}" for u in self.unsupported_claims))
        if self.technical_errors:
            parts.append("TECHNICAL_ERRORS:\n" + "\n".join(f"- {t}" for t in self.technical_errors))
        if self.verdict:
            parts.append(f"VERDICT:\n{self.verdict}")
        return "\n\n".join(parts) if parts else "(none)"


class Critic2Output(BaseModel):
    missing_information: list[str] = Field(default_factory=list)
    structure_problems: list[str] = Field(default_factory=list)
    suggested_improvements: list[str] = Field(default_factory=list)
    completeness_score: int = Field(default=0, ge=0, le=100)
    raw_evaluation: str = Field(default="")

    def to_prompt_string(self) -> str:
        if self.raw_evaluation and not any([self.missing_information, self.structure_problems, self.suggested_improvements]) and self.completeness_score == 0:
            return self.raw_evaluation
        parts = []
        if self.missing_information:
            parts.append("MISSING_INFORMATION:\n" + "\n".join(f"- {m}" for m in self.missing_information))
        if self.structure_problems:
            parts.append("STRUCTURE_PROBLEMS:\n" + "\n".join(f"- {s}" for s in self.structure_problems))
        if self.suggested_improvements:
            parts.append("SUGGESTED_IMPROVEMENTS:\n" + "\n".join(f"- {s}" for s in self.suggested_improvements))
        parts.append(f"COMPLETENESS_SCORE:\n{self.completeness_score}")
        return "\n\n".join(parts)


class RevisionerOutput(BaseModel):
    revised_answer: str = Field(default="")
    changes_made: list[str] = Field(default_factory=list)

    def to_prompt_string(self) -> str:
        return self.revised_answer


class SummarizerOutput(BaseModel):
    summary: str = Field(default="")
    key_points: list[str] = Field(default_factory=list)

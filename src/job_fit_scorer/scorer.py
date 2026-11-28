""" LMM judgement is separated from python arithmetics...
The LLM evaluates each requirement against your resume and produces RubricAssessment (must_have_score, experience_depth_score, domain_and_bonus_score, and unmet_hard_blockers).

Python computes the weighted score (50% must-haves + 30% experience depth + 20% domain/bonus) and applies a hard-blocker penalty cap (<= 58%) if a strict dealbreaker (like a mandatory proprietary tool) has zero evidence.

Based on the resulting score, Python routes into one of two structured coaching prompts:

    > 75% (strong_fit): Generates What the Job Emphasizes, How to Put Your Best Foot Forward, and Targeted Interview Prep.

    60% – 75% (borderline_fit): Generates Exact Lacking Gaps and Transferable Bridges from your existing background.
"""

from __future__ import annotations
from pydantic import BaseModel, Field

from .config import BORDERLINE_FIT_THRESHOLD, STRONG_FIT_THRESHOLD
from .llm import generate_structured
from .retriever import ResumeRetriever
from .schemas import FitReport, JobPostingSpecs, RubricAssessment


class StrongFitCoaching(BaseModel):
    job_emphasis_summary: list[str] = Field(
        description="3-5 bullet points explaining what this employer stresses most across the JD"
    )
    best_foot_forward: list[str] = Field(
        description="Concrete ways to position the candidate's actual projects, metrics, and skills to stand out"
    )
    interview_prep_questions: list[str] = Field(
        description="5-7 role-specific technical and behavioral interview questions tailored to this JD and resume"
    )
    questions_to_ask_interviewer: list[str] = Field(
        description="3-4 sharp, high-signal questions the candidate should ask the hiring manager"
    )


class GapAnalysisCoaching(BaseModel):
    lacking_gaps: list[str] = Field(
        description="Specific missing skills, tools, or experience depths preventing a >75% match"
    )
    transferable_bridges: list[str] = Field(
        description="Adjacent skills or projects in the resume that can partially mitigate those gaps"
    )


RUBRIC_PROMPT = """
You are a strict, realistic technical hiring bar-raiser evaluating a candidate's resume against a job description.
Score each dimension from 0 to 100 based ONLY on verifiable evidence in the candidate's resume:
- must_have_score (0-100): How well the resume satisfies the required skills and qualifications.
- experience_depth_score (0-100): Alignment of seniority, scope, ownership, and quantified impact.
- domain_and_bonus_score (0-100): Overlap with nice-to-have skills and industry context.
- unmet_hard_blockers: List ONLY true dealbreakers from 'hard_blockers' where the resume has zero direct evidence.
- requirement_matches: Evaluate every must-have skill and hard blocker with status ('matched', 'partial', 'missing') and a direct quote/reference from the resume.
Do not give credit for skills that are not evidenced in the resume.
"""


def compute_callback_probability(rubric: RubricAssessment) -> int:
    """Compute weighted callback probability and enforce hard-blocker caps in Python."""
    raw_score = (
        0.50 * rubric.must_have_score
        + 0.30 * rubric.experience_depth_score
        + 0.20 * rubric.domain_and_bonus_score
    )
    score = round(raw_score)
    # Any unmet mandatory hard blocker caps callback probability below the borderline threshold
    if rubric.unmet_hard_blockers:
        score = min(score, BORDERLINE_FIT_THRESHOLD - 2)
    return max(0, min(100, score))


def evaluate_job_fit(
    job_spec: JobPostingSpecs, resume_md: str
) -> tuple[FitReport, str]:
    """Run evidence retrieval, rubric scoring, and conditional coaching."""
    retriever = ResumeRetriever(resume_md)
    queries = (
        job_spec.must_have_skills
        + job_spec.hard_blocks
        + job_spec.key_responsabilities
    )
    matched_evidence = retriever.retrieve_for_requirements(queries)

    rubric_input = (
        f"{RUBRIC_PROMPT}\n\n"
        f"STRUCTURED JOB POSTING:\n{job_spec.model_dump_json(indent=2)}\n\n"
        f"RETRIEVED KEY RESUME EVIDENCE:\n{matched_evidence}\n\n"
        f"FULL CANDIDATE RESUME:\n{resume_md}"
    )
    rubric, provider_used = generate_structured(
        prompt=rubric_input,
        schema=RubricAssessment,
        temperature=0.1,
    )

    probability = compute_callback_probability(rubric)

    if probability > STRONG_FIT_THRESHOLD:
        tier = "strong_fit"
        prep_prompt = (
            "The candidate is a STRONG FIT (>75% callback probability) for this role.\n"
            "Generate a tactical positioning and interview preparation guide grounded in their real resume.\n"
            "1. Summarize what the job emphasizes most.\n"
            "2. Explain how the candidate should put their best foot forward (specific projects, metrics, and framing).\n"
            "3. Provide tailored technical/behavioral interview prep questions and smart questions to ask the interviewer.\n\n"
            f"JOB SPEC:\n{job_spec.model_dump_json(indent=2)}\n\n"
            f"RUBRIC & EVIDENCE:\n{rubric.model_dump_json(indent=2)}\n\n"
            f"CANDIDATE RESUME:\n{resume_md}"
        )
        coaching, _ = generate_structured(
            prompt=prep_prompt,
            schema=StrongFitCoaching,
            temperature=0.3,
        )
        return (
            FitReport(
                callback_probability=probability,
                tier=tier,
                job_spec=job_spec,
                rubric=rubric,
                job_emphasis_summary=coaching.job_emphasis_summary,
                best_foot_forward=coaching.best_foot_forward,
                interview_prep_questions=coaching.interview_prep_questions,
                questions_to_ask_interviewer=coaching.questions_to_ask_interviewer,
            ),
            provider_used,
        )

    tier = "borderline_fit" if probability >= BORDERLINE_FIT_THRESHOLD else "low_fit"
    gap_prompt = (
        f"The candidate scored {probability}% callback probability ({tier}) for this role.\n"
        "Provide an honest, constructive breakdown:\n"
        "1. lacking_gaps: Exact missing skills, tools, or experience depths keeping them below >75%.\n"
        "2. transferable_bridges: Adjacent skills or achievements from their resume that could partially bridge those gaps.\n\n"
        f"JOB SPEC:\n{job_spec.model_dump_json(indent=2)}\n\n"
        f"RUBRIC & EVIDENCE:\n{rubric.model_dump_json(indent=2)}\n\n"
        f"CANDIDATE RESUME:\n{resume_md}"
    )
    gaps, _ = generate_structured(
        prompt=gap_prompt,
        schema=GapAnalysisCoaching,
        temperature=0.2,
    )
    return (
        FitReport(
            callback_probability=probability,
            tier=tier,
            job_spec=job_spec,
            rubric=rubric,
            lacking_gaps=gaps.lacking_gaps,
            transferable_bridges=gaps.transferable_bridges,
        ),
        provider_used,
    )
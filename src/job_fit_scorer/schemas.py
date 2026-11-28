""" Data contracts: schemas.py & ingest.py convert the raw screenshot into valid python objects we can work on. """

from __future__ import annotations #-- To 
from typing import Literal
from pydantic import BaseModel, Field

class JobPostingSpecs(BaseModel):
    """ This class uses a vision capable LLM to read the job posting directly embedding context and hierarchy """
    role_title: str = Field(description="Exact job title from the posting")
    company : str | None = Field(
        default=None, 
        description="Company name if visible")
    must_have_skills : list[str] = Field(
        default_factory=list,
        description="Core technical and functional skills explicitly required")
    nice_to_have_skills :list[str] = Field(
        default_factory=list,
        description="Preferred, bonus, or desireable qualifications")
    hard_blocks: list[str] = Field(
        default_factory=list,
        description="Non-negotiable constraints: required years/seniority level, mandatory tools, work authorization, location/onsite rules"
    )
    key_responsabilities: list[str] = Field(
        default_factory=list,
        description="Day-to-day duties and deliverables")
    emphasized_themes: list[str] = Field(
        default_factory=list,
        description="Top 3-5 themes repeated or heavily stressed in the posting"
        )
    
    
class RequirementMatch(BaseModel):
    """ Evidence-based evaluation of a single requirement against the resume """
    requirement: str
    status: Literal["matched","partial match", "missing"]
    resume_evidence: str = Field(description="Direct quote or concrete project/role evidence from resume, or 'None found'")
    
class RubricAssessment(BaseModel):
    """ LLM-generated rubric sub-scores grounded in resume evidence. """
    must_have_score: int = Field(
        ge=0,
        le=100,
        description="0-100 score for alignment wooth must-have skills"
    )
    experience_depth_score: int = Field(
        ge=0,
        le=100,
        description="0-100 score for seniority, scope and measurable impact"
    )
    domain_and_bonus_score: int = Field(
        ge=0,
        le=100,
        description="0-100 score for nice-to-haves and domain overlaps"
    )
    unmet_hard_blockers: list[str] = Field(
        default_factory=list,
        description="Hard blockers from the JD that have zero evidence in the resume"
    )
    requirement_matches: list[RequirementMatch] = Field(default_factory=list)
    
class FitReport(BaseModel):
    """ Final deterministic output routed by probability of callback """
    callback_probability: int = Field(ge=0, le=100)
    tier: Literal["strong_fit", "borderline_fit", "low_fit"]
    job_spec: JobPostingSpecs
    rubric: RubricAssessment
    
    # When Probability > 75
    job_emphasis_summary: list[str] = Field(default_factory=list)
    best_foot_forward: list[str] = Field(default_factory=list)
    interview_prep_questions: list[str] = Field(default_factory=list)
    questions_to_ask_interviewer: list[str] = Field(default_factory=list)
    
    # When 60 > Probability > 75
    lacking_gaps: list[str] = Field(default_factory=list)
    transferable_bridges: list[str] = Field(default_factory=list)
    
    
class WorkExperienceItem(BaseModel):
    role: str
    company: str
    location: str | None = None
    period: str | None = None
    highlights: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    degree: str
    institution: str
    location: str | None = None
    period: str | None = None


class ProjectItem(BaseModel):
    name: str
    description: str
    url: str | None = None
    
class SkillCategoryItem(BaseModel):
    category: str = Field(description="Skill category name, e.g. Programming, Data Engineering, BI")
    skills: list[str] = Field(default_factory=list)


class ResumeProfile(BaseModel):
    """Structured JSON representation of a candidate resume."""
    full_name: str
    headline: str | None = None
    location: str | None = None
    languages: list[str] = Field(default_factory=list)
    summary: str | None = None
    work_experience: list[WorkExperienceItem] = Field(default_factory=list)
    technical_skills: list[SkillCategoryItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)


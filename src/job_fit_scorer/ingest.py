""" When you upload a screenshot of a job description, It shouldn't just pick OCR text.
This script extracts a structured JD using pydantic"""
from __future__ import annotations
from .llm import generate_structured
from .schemas import JobPostingSpecs

EXTRACTION_PROMPT = """
You are an expert technical recruiter analyzing a job posting.
Extract all details accurately from the attached job description screenshot or text.
Pay special attention to:
1. Hard blockers: mandatory specific platforms/tools (e.g., "Hands-on experience with Pendo is required"), strict geographic/country restrictions, or mandatory years of experience.
2. Emphasized themes: concepts, tools, or outcomes mentioned repeatedly across both responsibilities and qualifications.
Do not invent requirements that are not present in the source.
"""


def extract_jd_from_image(
    image_bytes: bytes, mime_type: str = "image/png"
) -> tuple[JobPostingSpecs, str]:
    return generate_structured(
        prompt=EXTRACTION_PROMPT,
        schema=JobPostingSpecs,
        image_bytes=image_bytes,
        mime_type=mime_type,
        temperature=0.1,
    )


def extract_jd_from_text(raw_text: str) -> tuple[JobPostingSpecs, str]:
    return generate_structured(
        prompt=f"{EXTRACTION_PROMPT}\n\nJOB DESCRIPTION TEXT:\n{raw_text}",
        schema=JobPostingSpecs,
        temperature=0.1,
    )
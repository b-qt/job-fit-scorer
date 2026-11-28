""" This script parses resume into markdown """

from __future__ import annotations
import io
from pathlib import Path
from markitdown import MarkItDown

from .llm import generate_structured
from .schemas import ResumeProfile

RESUME_PARSE_PROMPT = """
You are a precise resume parser. Extract structured information from the resume below
into the requested JSON schema. Do not invent roles, dates, metrics, or skills that are not present.
"""


def raw_upload_to_text(file_bytes: bytes, filename: str) -> str:
    """Convert uploaded resume bytes (.md, .txt, .pdf, .docx) to plain/Markdown text."""
    ext = Path(filename).suffix.lower()
    if ext in {".md", ".txt"}:
        return file_bytes.decode("utf-8", errors="replace")

    converter = MarkItDown()
    result = converter.convert_stream(io.BytesIO(file_bytes), file_extension=ext or None)
    return result.text_content or ""


def build_resume_json(
    file_bytes: bytes, filename: str, mime_type: str = "image/png"
) -> tuple[ResumeProfile, str]:
    """Build a validated ResumeProfile JSON object from an uploaded resume."""
    ext = Path(filename).suffix.lower()
    if ext in {".png", ".jpg", ".jpeg", ".webp"}:
        return generate_structured(
            prompt=RESUME_PARSE_PROMPT,
            schema=ResumeProfile,
            image_bytes=file_bytes,
            mime_type=mime_type,
            temperature=0.1,
        )

    extracted_text = raw_upload_to_text(file_bytes, filename)
    if not extracted_text.strip():
        raise ValueError(f"Could not extract text from uploaded resume '{filename}'.")

    return generate_structured(
        prompt=f"{RESUME_PARSE_PROMPT}\n\nRESUME CONTENT:\n{extracted_text}",
        schema=ResumeProfile,
        temperature=0.1,
    )


def resume_json_to_markdown(profile: ResumeProfile) -> str:
    """Deterministically convert a ResumeProfile JSON object into clean Markdown."""
    lines: list[str] = [f"# {profile.full_name}"]
    if profile.headline:
        lines.append(f"**{profile.headline}**")
    lines.append("")

    meta: list[str] = []
    if profile.location:
        meta.append(f"- **Location:** {profile.location}")
    if profile.languages:
        meta.append(f"- **Languages:** {', '.join(profile.languages)}")
    if meta:
        lines.append("## Location & Languages")
        lines.extend(meta)
        lines.append("")

    if profile.summary:
        lines.extend(["## Summary", profile.summary.strip(), ""])

    if profile.work_experience:
        lines.append("## Work Experience")
        lines.append("")
        for exp in profile.work_experience:
            header = f"### {exp.role} — {exp.company}"
            details = [x for x in [exp.location, exp.period] if x]
            if details:
                header += f" ({', '.join(details)})"
            lines.append(header)
            for bullet in exp.highlights:
                lines.append(f"- {bullet}")
            lines.append("")

    if profile.technical_skills:
        lines.append("## Technical Skills")
        for item in profile.technical_skills:
            if item.skills:
                lines.append(f"- **{item.category}:** {', '.join(item.skills)}")
        lines.append("")

    if profile.education:
        lines.append("## Education")
        for edu in profile.education:
            inst = f"**{edu.institution}**"
            if edu.location:
                inst += f" ({edu.location})"
            period = f" — {edu.period}" if edu.period else ""
            lines.append(f"- {inst}: {edu.degree}{period}")
        lines.append("")

    if profile.projects:
        lines.append("## Projects")
        for proj in profile.projects:
            line = f"- **{proj.name}:** {proj.description}"
            if proj.url:
                line += f" — {proj.url}"
            lines.append(line)
        lines.append("")

    return "\n".join(lines).strip() + "\n"
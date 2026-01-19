"""
Resume Analyzer Service
Single-pass GPT analysis that directly returns strategic rewrites.
"""
import logging
from pathlib import Path
from typing import Any, Dict, List

from ..config import PROMPTS_DIR, max_completion_tokens
from .gpt_client import get_client

logger = logging.getLogger(__name__)


def load_analyzer_prompt() -> str:
    """Load the analyzer prompt from file."""
    prompt_path = PROMPTS_DIR / "gap_analysis.txt"
    if prompt_path.exists():
        return prompt_path.read_text()
    
    logger.warning(f"Prompt file not found: {prompt_path}, using default")
    return "You are a resume analyst. Return improvements as JSON."


def analyze_and_rewrite(
    job_description: str,
    resume_sections: Dict[str, str],
    api_key: str = None
) -> Dict[str, Any]:
    """
    Analyze resume against job description and generate strategic rewrites.
    """
    logger.info("Starting resume analysis and rewrite (single-pass)")
    
    client = get_client(api_key)
    system_prompt = load_analyzer_prompt()
    
    # Format resume sections for the prompt
    resume_text = format_sections_for_prompt(resume_sections)
    
    user_prompt = f"""## Target Job Description:
{job_description}

## Current Resume Sections:
{resume_text}
"""
    
    try:
        result = client.chat_completion_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_completion_tokens=max_completion_tokens
        )
        
        logger.info(f"Analysis complete: received response with keys: {list(result.keys())}")
        logger.debug(f"Full response: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Resume analysis failed: {e}")
        raise


def format_sections_for_prompt(sections: Dict[str, str]) -> str:
    """Format resume sections for inclusion in GPT prompt."""
    parts = []
    for name, content in sections.items():
        parts.append(f"### {name.upper()}\n```latex\n{content}\n```")
    return "\n\n".join(parts)


def convert_to_patches(analysis_result: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    Convert the analysis result to patches.
    
    Expected format from GPT:
    {
        "summary": {"old_summary": "...", "new_summary": "..."},
        "skills": {"skill_set_to_remove": "...", "skill_sets_to_update": [...]},
        "experience": [{"experience_name": "...", "old_experience_bullet": "...", ...}],
        "projects": [{"project_name": "...", "old_project_bullet": "...", ...}]
    }
    """
    patches = []
    
    # Handle summary
    summary_data = analysis_result.get("summary", {})
    if isinstance(summary_data, dict):
        old_summary = summary_data.get("old_summary", "")
        new_summary = summary_data.get("new_summary", "")
        if old_summary and new_summary and old_summary.strip():
            patches.append({
                "section": "summary",
                "original": old_summary,
                "updated": new_summary,
                "action": "replace",
                "subsection": "summary"
            })
            logger.info(f"Added summary patch: {old_summary[:50]}...")
    
    # Handle skills
    skills_data = analysis_result.get("skills", {})
    if isinstance(skills_data, dict):
        # Handle skill set removal
        skill_to_remove = skills_data.get("skill_set_to_remove", "")
        if skill_to_remove and skill_to_remove.strip():
            patches.append({
                "section": "skills",
                "original": skill_to_remove,
                "updated": "",
                "action": "remove",
                "subsection": "remove"
            })
            logger.info(f"Added skill removal patch: {skill_to_remove[:50]}...")
        
        # Handle skill set updates (now an array)
        skill_updates = skills_data.get("skill_sets_to_update", [])
        if isinstance(skill_updates, list):
            for update in skill_updates:
                if isinstance(update, dict):
                    skill_name = update.get("skill_set_name", "")
                    old_skill = update.get("old_skill_set", "")
                    new_skill = update.get("new_skill_set", "")
                    if old_skill and new_skill and old_skill.strip():
                        patches.append({
                            "section": "skills",
                            "original": old_skill,
                            "updated": new_skill,
                            "action": "replace",
                            "subsection": skill_name
                        })
                        logger.info(f"Added skill update patch: {skill_name}")
    
    # Handle experience (now an array)
    experience_data = analysis_result.get("experience", [])
    if isinstance(experience_data, list):
        for exp in experience_data:
            if isinstance(exp, dict):
                exp_name = exp.get("experience_name", "")
                
                # Handle bullet removal
                bullet_to_remove = exp.get("bullet_to_remove", "")
                if bullet_to_remove and bullet_to_remove.strip():
                    patches.append({
                        "section": "experience",
                        "original": bullet_to_remove,
                        "updated": "",
                        "action": "remove",
                        "subsection": exp_name
                    })
                    logger.info(f"Added experience removal patch for: {exp_name}")
                
                # Handle bullet replacement
                old_bullet = exp.get("old_experience_bullet", "")
                new_bullet = exp.get("new_experience_bullet", "")
                if old_bullet and new_bullet and old_bullet.strip():
                    patches.append({
                        "section": "experience",
                        "original": old_bullet,
                        "updated": new_bullet,
                        "action": "replace",
                        "subsection": exp_name
                    })
                    logger.info(f"Added experience replace patch for: {exp_name}")
    # Also handle if it's a dict (old format compatibility)
    elif isinstance(experience_data, dict):
        for exp_name, exp_updates in experience_data.items():
            if isinstance(exp_updates, dict):
                bullet_to_remove = exp_updates.get("bullet_to_remove", "")
                if bullet_to_remove and bullet_to_remove.strip():
                    patches.append({
                        "section": "experience",
                        "original": bullet_to_remove,
                        "updated": "",
                        "action": "remove",
                        "subsection": exp_name
                    })
                
                old_bullet = exp_updates.get("old_experience_bullet", "")
                new_bullet = exp_updates.get("new_experience_bullet", "")
                if old_bullet and new_bullet and old_bullet.strip():
                    patches.append({
                        "section": "experience",
                        "original": old_bullet,
                        "updated": new_bullet,
                        "action": "replace",
                        "subsection": exp_name
                    })
    
    # Handle projects (now an array)
    projects_data = analysis_result.get("projects", [])
    if isinstance(projects_data, list):
        for proj in projects_data:
            if isinstance(proj, dict):
                proj_name = proj.get("project_name", "")
                
                # Handle bullet removal
                bullet_to_remove = proj.get("bullet_to_remove", "")
                if bullet_to_remove and bullet_to_remove.strip():
                    patches.append({
                        "section": "projects",
                        "original": bullet_to_remove,
                        "updated": "",
                        "action": "remove",
                        "subsection": proj_name
                    })
                    logger.info(f"Added project removal patch for: {proj_name}")
                
                # Handle bullet replacement
                old_bullet = proj.get("old_project_bullet", "")
                new_bullet = proj.get("new_project_bullet", "")
                if old_bullet and new_bullet and old_bullet.strip():
                    patches.append({
                        "section": "projects",
                        "original": old_bullet,
                        "updated": new_bullet,
                        "action": "replace",
                        "subsection": proj_name
                    })
                    logger.info(f"Added project replace patch for: {proj_name}")
    # Also handle if it's a dict (old format compatibility)
    elif isinstance(projects_data, dict):
        for proj_name, proj_updates in projects_data.items():
            if isinstance(proj_updates, dict):
                bullet_to_remove = proj_updates.get("bullet_to_remove", "")
                if bullet_to_remove and bullet_to_remove.strip():
                    patches.append({
                        "section": "projects",
                        "original": bullet_to_remove,
                        "updated": "",
                        "action": "remove",
                        "subsection": proj_name
                    })
                
                old_bullet = proj_updates.get("old_project_bullet", "")
                new_bullet = proj_updates.get("new_project_bullet", "")
                if old_bullet and new_bullet and old_bullet.strip():
                    patches.append({
                        "section": "projects",
                        "original": old_bullet,
                        "updated": new_bullet,
                        "action": "replace",
                        "subsection": proj_name
                    })
    
    logger.info(f"Converted analysis to {len(patches)} patches")
    return patches

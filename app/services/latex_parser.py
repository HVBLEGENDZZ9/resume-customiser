"""
LaTeX Parser Service
Extracts editable sections from LaTeX resume using section markers.
"""
import logging
import re
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from ..config import SECTION_MARKERS

logger = logging.getLogger(__name__)


@dataclass
class SectionData:
    """Represents an extracted section from the resume."""
    name: str
    content: str
    start_offset: int
    end_offset: int
    start_marker: str
    end_marker: str


def extract_sections(resume_content: str) -> Dict[str, SectionData]:
    """
    Extract all editable sections from the resume.
    
    Args:
        resume_content: The full LaTeX resume content
        
    Returns:
        Dictionary mapping section names to SectionData objects
    """
    sections: Dict[str, SectionData] = {}
    
    for section_name, (start_marker, end_marker) in SECTION_MARKERS.items():
        section = extract_section(resume_content, section_name, start_marker, end_marker)
        if section:
            sections[section_name] = section
            logger.debug(f"Extracted section '{section_name}' ({len(section.content)} chars)")
        else:
            logger.warning(f"Section '{section_name}' not found in resume")
    
    return sections


def extract_section(
    content: str, 
    name: str, 
    start_marker: str, 
    end_marker: str
) -> Optional[SectionData]:
    """
    Extract a single section from the resume content.
    
    Args:
        content: The full resume content
        name: Section name
        start_marker: The marker indicating section start
        end_marker: The marker indicating section end
        
    Returns:
        SectionData object or None if section not found
    """
    start_idx = content.find(start_marker)
    if start_idx == -1:
        return None
    
    end_idx = content.find(end_marker)
    if end_idx == -1:
        return None
    
    if end_idx <= start_idx:
        logger.error(f"Invalid section markers for '{name}': end before start")
        return None
    
    # Content is between the markers (after start marker, before end marker)
    content_start = start_idx + len(start_marker)
    content_end = end_idx
    
    section_content = content[content_start:content_end].strip()
    
    return SectionData(
        name=name,
        content=section_content,
        start_offset=content_start,
        end_offset=content_end,
        start_marker=start_marker,
        end_marker=end_marker
    )


def replace_section(
    resume_content: str, 
    section: SectionData, 
    new_content: str
) -> str:
    """
    Replace a section's content in the resume.
    
    Args:
        resume_content: The full resume content
        section: The section to replace
        new_content: The new content for the section
        
    Returns:
        Updated resume content
    """
    # Preserve newlines around content
    formatted_content = f"\n{new_content.strip()}\n"
    
    new_resume = (
        resume_content[:section.start_offset] +
        formatted_content +
        resume_content[section.end_offset:]
    )
    
    logger.debug(f"Replaced section '{section.name}'")
    return new_resume


def get_section_summary(sections: Dict[str, SectionData]) -> Dict[str, str]:
    """
    Get a summary of all sections (just the content, for GPT input).
    
    Args:
        sections: Dictionary of extracted sections
        
    Returns:
        Dictionary mapping section names to their content
    """
    return {name: section.content for name, section in sections.items()}


def validate_section_markers(resume_content: str) -> Tuple[bool, list]:
    """
    Validate that all required section markers are present.
    
    Args:
        resume_content: The resume content to validate
        
    Returns:
        Tuple of (is_valid, list of missing markers)
    """
    missing = []
    
    for section_name, (start_marker, end_marker) in SECTION_MARKERS.items():
        if start_marker not in resume_content:
            missing.append(f"{section_name} start marker")
        if end_marker not in resume_content:
            missing.append(f"{section_name} end marker")
    
    return len(missing) == 0, missing

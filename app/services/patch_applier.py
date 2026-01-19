"""
Patch Applier Service
Safely applies text patches to the resume content.
Updated to handle removals and replacements.
"""
import logging
import re
from dataclasses import dataclass
from typing import Dict, List

from .latex_parser import SectionData, extract_sections, replace_section

logger = logging.getLogger(__name__)


@dataclass
class PatchResult:
    """Result of applying patches."""
    success: bool
    modified_sections: List[str]
    applied_patches: int
    failed_patches: int
    errors: List[str]
    new_content: str


def apply_patches(
    resume_content: str,
    patches: List[Dict[str, str]]
) -> PatchResult:
    """
    Apply a list of patches to the resume content.
    
    Args:
        resume_content: The original resume content
        patches: List of patches with 'section', 'original', 'updated', 'action'
                 action can be 'replace' or 'remove'
        
    Returns:
        PatchResult with status and modified content
    """
    logger.info(f"Applying {len(patches)} patches")
    
    if not patches:
        return PatchResult(
            success=True,
            modified_sections=[],
            applied_patches=0,
            failed_patches=0,
            errors=[],
            new_content=resume_content
        )
    
    current_content = resume_content
    modified_sections = set()
    applied_count = 0
    failed_count = 0
    errors = []
    
    # Extract sections for processing
    sections = extract_sections(current_content)
    
    for patch in patches:
        section_name = patch.get("section", "").lower()
        original = patch.get("original", "")
        updated = patch.get("updated", "")
        action = patch.get("action", "replace")
        subsection = patch.get("subsection", "")
        
        if section_name not in sections:
            error_msg = f"Section '{section_name}' not found in resume"
            logger.warning(error_msg)
            errors.append(error_msg)
            failed_count += 1
            continue
        
        section = sections[section_name]
        
        if not original:
            error_msg = f"Empty original text for section '{section_name}'"
            logger.warning(error_msg)
            errors.append(error_msg)
            failed_count += 1
            continue
        
        if original not in section.content:
            # Try a more flexible match (normalize whitespace)
            normalized_original = normalize_whitespace(original)
            normalized_content = normalize_whitespace(section.content)
            
            if normalized_original not in normalized_content:
                error_msg = f"Original text not found in section '{section_name}' ({subsection}): {original[:50]}..."
                logger.warning(error_msg)
                errors.append(error_msg)
                failed_count += 1
                continue
            else:
                # Find the actual original text in content using regex
                original = find_matching_text(section.content, original)
                if not original:
                    error_msg = f"Could not find matching text in section '{section_name}'"
                    logger.warning(error_msg)
                    errors.append(error_msg)
                    failed_count += 1
                    continue
        
        # Apply the patch based on action
        if action == "remove":
            # Remove the text (including the line if it's a bullet point)
            new_section_content = remove_text(section.content, original)
            logger.debug(f"Removed text from section '{section_name}' ({subsection})")
        else:
            # Replace the text
            new_section_content = section.content.replace(original, updated, 1)
            logger.debug(f"Applied replacement to section '{section_name}' ({subsection})")
        
        current_content = replace_section(current_content, section, new_section_content)
        applied_count += 1
        modified_sections.add(section_name)
        
        # Re-extract sections with updated offsets for next iteration
        sections = extract_sections(current_content)
    
    success = applied_count > 0
    
    result = PatchResult(
        success=success,
        modified_sections=list(modified_sections),
        applied_patches=applied_count,
        failed_patches=failed_count,
        errors=errors,
        new_content=current_content
    )
    
    logger.info(f"Patch application complete: {applied_count} applied, {failed_count} failed")
    return result


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace in text for flexible matching."""
    return ' '.join(text.split())


def find_matching_text(content: str, target: str) -> str:
    """
    Find the actual matching text in content, accounting for whitespace differences.
    """
    # Try to find a substring that matches when whitespace is normalized
    target_normalized = normalize_whitespace(target)
    
    # Try sliding window approach
    words = target_normalized.split()
    if not words:
        return ""
    
    # Find the first word and try to match from there
    first_word = words[0]
    start_positions = [m.start() for m in re.finditer(re.escape(first_word), content)]
    
    for start in start_positions:
        # Try to find the end of the matching region
        for end in range(start + len(first_word), min(start + len(target) * 2, len(content)) + 1):
            candidate = content[start:end]
            if normalize_whitespace(candidate) == target_normalized:
                return candidate
    
    return ""


def remove_text(content: str, text_to_remove: str) -> str:
    """
    Remove text from content, handling bullet points and line cleanup.
    """
    # Check if it's a bullet point (starts with \item)
    if '\\item' in text_to_remove:
        # Remove the entire bullet including newlines around it
        pattern = re.escape(text_to_remove)
        new_content = re.sub(pattern + r'\s*\n?', '', content, count=1)
        return new_content
    else:
        # Simple removal with line cleanup
        lines = content.split('\n')
        new_lines = []
        for line in lines:
            if text_to_remove in line:
                # Remove the text from the line
                new_line = line.replace(text_to_remove, '', 1).strip()
                if new_line and new_line != '\\\\':
                    new_lines.append(new_line)
                # Skip empty lines after removal
            else:
                new_lines.append(line)
        return '\n'.join(new_lines)


def preview_patches(
    resume_content: str,
    patches: List[Dict[str, str]]
) -> List[Dict[str, str]]:
    """
    Generate a preview of what patches would do without applying them.
    """
    sections = extract_sections(resume_content)
    previews = []
    
    for patch in patches:
        section_name = patch.get("section", "").lower()
        original = patch.get("original", "")
        updated = patch.get("updated", "")
        action = patch.get("action", "replace")
        subsection = patch.get("subsection", "")
        
        preview = {
            "section": section_name,
            "subsection": subsection,
            "original": original,
            "updated": updated if action == "replace" else "(REMOVE)",
            "action": action,
            "status": "pending"
        }
        
        if section_name not in sections:
            preview["status"] = "error"
            preview["error"] = "Section not found"
        elif not original:
            preview["status"] = "error"
            preview["error"] = "Empty original text"
        elif original not in sections[section_name].content:
            # Try normalized match
            if normalize_whitespace(original) in normalize_whitespace(sections[section_name].content):
                preview["status"] = "ready"
                preview["note"] = "Matched with normalized whitespace"
            else:
                preview["status"] = "error"
                preview["error"] = "Original text not found"
        else:
            preview["status"] = "ready"
        
        previews.append(preview)
    
    return previews


def apply_analysis_result(
    resume_content: str,
    analysis_result: Dict
) -> PatchResult:
    """
    Apply the analysis result directly to the resume content.
    """
    from .resume_analyzer import convert_to_patches
    
    patches = convert_to_patches(analysis_result)
    return apply_patches(resume_content, patches)

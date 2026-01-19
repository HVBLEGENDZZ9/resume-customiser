"""
Services module for ResumeGPT LaTeX Editor.
"""
from .resume_loader import load_resume, save_resume, restore_from_backup
from .latex_parser import extract_sections, replace_section, get_section_summary, validate_section_markers
from .gpt_client import GPTClient, get_client
from .resume_analyzer import analyze_and_rewrite, convert_to_patches
from .patch_applier import apply_patches, preview_patches, apply_analysis_result
from .validator import validate_latex, compare_item_counts

__all__ = [
    'load_resume',
    'save_resume',
    'restore_from_backup',
    'extract_sections',
    'replace_section',
    'get_section_summary',
    'validate_section_markers',
    'GPTClient',
    'get_client',
    'analyze_and_rewrite',
    'convert_to_patches',
    'apply_patches',
    'preview_patches',
    'apply_analysis_result',
    'validate_latex',
    'compare_item_counts',
]

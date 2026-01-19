"""
API Routes for ResumeGPT LaTeX Editor
Updated to use source/output resume pattern:
- Read from SOURCE_RESUME_PATH (og-version.tex)
- Write to OUTPUT_RESUME_PATH (resume.tex)
"""
import logging
from typing import List, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from ..config import SOURCE_RESUME_PATH, OUTPUT_RESUME_PATH
from ..services import (
    load_resume,
    save_resume,
    restore_from_backup,
    extract_sections,
    get_section_summary,
    validate_section_markers,
    analyze_and_rewrite,
    convert_to_patches,
    apply_patches,
    preview_patches,
    validate_latex,
    compare_item_counts,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ============ Request/Response Models ============

class GenerateRequest(BaseModel):
    """Request model for resume generation."""
    job_description: str = Field(..., min_length=50, description="The target job description")
    compile_check: bool = Field(False, description="Whether to verify LaTeX compilation")


class GenerateResponse(BaseModel):
    """Response model for resume generation."""
    status: str
    modified_sections: List[str]
    patches_applied: int
    analysis_result: dict
    validation_warnings: List[str] = []
    message: str = ""
    output_path: str = ""


class PreviewRequest(BaseModel):
    """Request model for preview."""
    job_description: str = Field(..., min_length=50)


class PreviewResponse(BaseModel):
    """Response model for preview."""
    analysis_result: dict
    proposed_patches: List[dict]
    preview_available: bool


class StatusResponse(BaseModel):
    """Response model for status check."""
    status: str
    source_resume_loaded: bool
    sections_found: List[str]
    source_path: str
    output_path: str
    validation_errors: List[str] = []


class RestoreResponse(BaseModel):
    """Response model for restore operation."""
    status: str
    message: str


# ============ API Endpoints ============

@router.get("/status", response_model=StatusResponse)
async def get_status():
    """
    Check the status of the source resume and validate its structure.
    """
    try:
        content = load_resume(str(SOURCE_RESUME_PATH))
        is_valid, missing = validate_section_markers(content)
        sections = extract_sections(content)
        
        return StatusResponse(
            status="ok" if is_valid else "warning",
            source_resume_loaded=True,
            sections_found=list(sections.keys()),
            source_path=str(SOURCE_RESUME_PATH),
            output_path=str(OUTPUT_RESUME_PATH),
            validation_errors=missing if not is_valid else []
        )
    except FileNotFoundError:
        return StatusResponse(
            status="error",
            source_resume_loaded=False,
            sections_found=[],
            source_path=str(SOURCE_RESUME_PATH),
            output_path=str(OUTPUT_RESUME_PATH),
            validation_errors=["Source resume file not found (og-version.tex)"]
        )
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/preview", response_model=PreviewResponse)
async def preview_changes(request: PreviewRequest):
    """
    Preview the changes that would be made without applying them.
    Reads from SOURCE_RESUME_PATH (og-version.tex).
    """
    try:
        # Load and parse source resume
        logger.info(f"Loading source resume from {SOURCE_RESUME_PATH}")
        content = load_resume(str(SOURCE_RESUME_PATH))
        sections = extract_sections(content)
        section_contents = get_section_summary(sections)
        
        if not sections:
            raise HTTPException(
                status_code=400,
                detail="No editable sections found in resume. Ensure section markers are present."
            )
        
        # Run single-pass analysis
        logger.info("Running resume analysis for preview...")
        analysis_result = analyze_and_rewrite(request.job_description, section_contents)
        
        # Log the analysis result for debugging
        logger.info(f"Analysis result keys: {list(analysis_result.keys())}")
        
        # Convert to patches for preview
        patches = convert_to_patches(analysis_result)
        logger.info(f"Converted to {len(patches)} patches")
        
        # Preview patches without applying
        previews = preview_patches(content, patches)
        
        return PreviewResponse(
            analysis_result=analysis_result,
            proposed_patches=previews,
            preview_available=True
        )
        
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Source resume file not found (og-version.tex)")
    except Exception as e:
        logger.error(f"Preview failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate", response_model=GenerateResponse)
async def generate_resume(request: GenerateRequest):
    """
    Generate an updated resume tailored to the job description.
    
    Workflow:
    1. Read from SOURCE_RESUME_PATH (og-version.tex) - your stable base resume
    2. Run GPT analysis
    3. Apply patches
    4. Write to OUTPUT_RESUME_PATH (resume.tex) - the customized output
    """
    try:
        # Step 1: Load source resume (og-version.tex)
        logger.info(f"Loading source resume from {SOURCE_RESUME_PATH}")
        source_content = load_resume(str(SOURCE_RESUME_PATH))
        
        # Validate section markers
        is_valid, missing = validate_section_markers(source_content)
        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail=f"Source resume missing section markers: {', '.join(missing)}"
            )
        
        sections = extract_sections(source_content)
        section_contents = get_section_summary(sections)
        
        if not sections:
            raise HTTPException(
                status_code=400,
                detail="No editable sections found in source resume"
            )
        
        logger.info(f"Found {len(sections)} sections: {list(sections.keys())}")
        
        # Step 2: Single-pass GPT Analysis
        logger.info("Running resume analysis...")
        analysis_result = analyze_and_rewrite(request.job_description, section_contents)
        
        # Log analysis for debugging
        logger.info(f"Analysis result keys: {list(analysis_result.keys())}")
        
        # Convert to patches
        patches = convert_to_patches(analysis_result)
        logger.info(f"Converted to {len(patches)} patches")
        
        if not patches:
            # Still write the source to output even if no changes
            save_resume(str(OUTPUT_RESUME_PATH), source_content, backup=False)
            return GenerateResponse(
                status="no_changes",
                modified_sections=[],
                patches_applied=0,
                analysis_result=analysis_result,
                message="No improvements identified. Source resume copied to output.",
                output_path=str(OUTPUT_RESUME_PATH)
            )
        
        # Step 3: Apply patches to source content
        logger.info(f"Applying {len(patches)} patches...")
        patch_result = apply_patches(source_content, patches)
        
        if not patch_result.success and patch_result.applied_patches == 0:
            return GenerateResponse(
                status="patch_failed",
                modified_sections=[],
                patches_applied=0,
                analysis_result=analysis_result,
                validation_warnings=patch_result.errors,
                message="Failed to apply any patches. Check that GPT returned exact text matches.",
                output_path=""
            )
        
        # Step 4: Validate the modified LaTeX
        logger.info("Validating LaTeX...")
        validation = validate_latex(
            patch_result.new_content,
            compile_check=request.compile_check
        )
        
        if not validation.is_valid:
            logger.warning("Validation failed, aborting save")
            return GenerateResponse(
                status="validation_failed",
                modified_sections=[],
                patches_applied=0,
                analysis_result=analysis_result,
                validation_warnings=validation.errors,
                message="LaTeX validation failed. Output not written.",
                output_path=""
            )
        
        # Step 5: Check item counts haven't changed drastically
        items_ok, items_msg = compare_item_counts(source_content, patch_result.new_content)
        if not items_ok:
            validation.warnings.append(items_msg)
        
        # Step 6: Write to OUTPUT_RESUME_PATH (resume.tex)
        logger.info(f"Saving customized resume to {OUTPUT_RESUME_PATH}")
        save_resume(str(OUTPUT_RESUME_PATH), patch_result.new_content, backup=False)
        
        return GenerateResponse(
            status="success",
            modified_sections=patch_result.modified_sections,
            patches_applied=patch_result.applied_patches,
            analysis_result=analysis_result,
            validation_warnings=validation.warnings,
            message=f"Successfully applied {patch_result.applied_patches} improvements. Output written to resume.tex",
            output_path=str(OUTPUT_RESUME_PATH)
        )
        
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Source resume file not found (og-version.tex)")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/restore", response_model=RestoreResponse)
async def restore_output():
    """
    Reset the output resume by copying from the source.
    """
    try:
        # Load source and write to output
        source_content = load_resume(str(SOURCE_RESUME_PATH))
        save_resume(str(OUTPUT_RESUME_PATH), source_content, backup=False)
        
        return RestoreResponse(
            status="success",
            message=f"Output reset from source (og-version.tex -> resume.tex)"
        )
    except FileNotFoundError:
        return RestoreResponse(
            status="error",
            message="Source resume file not found (og-version.tex)"
        )
    except Exception as e:
        logger.error(f"Restore failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sections")
async def get_sections(source: bool = True):
    """
    Get the current content of all resume sections.
    
    Args:
        source: If True, read from source (og-version.tex). If False, read from output (resume.tex)
    """
    path = str(SOURCE_RESUME_PATH) if source else str(OUTPUT_RESUME_PATH)
    
    try:
        content = load_resume(path)
        sections = extract_sections(content)
        
        return {
            "source": source,
            "path": path,
            "sections": {
                name: {
                    "content": section.content,
                    "start_offset": section.start_offset,
                    "end_offset": section.end_offset
                }
                for name, section in sections.items()
            }
        }
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Resume file not found: {path}")
    except Exception as e:
        logger.error(f"Failed to get sections: {e}")
        raise HTTPException(status_code=500, detail=str(e))

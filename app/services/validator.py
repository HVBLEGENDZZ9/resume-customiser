"""
Validator Service
Validates LaTeX content to ensure it compiles correctly.
"""
import logging
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of validation checks."""
    is_valid: bool
    errors: List[str]
    warnings: List[str]


def validate_latex(content: str, compile_check: bool = False) -> ValidationResult:
    """
    Validate LaTeX content.
    
    Args:
        content: The LaTeX content to validate
        compile_check: Whether to attempt actual LaTeX compilation
        
    Returns:
        ValidationResult with status and any issues found
    """
    errors = []
    warnings = []
    
    # Check balanced braces
    brace_errors = check_balanced_braces(content)
    errors.extend(brace_errors)
    
    # Check balanced brackets
    bracket_errors = check_balanced_brackets(content)
    errors.extend(bracket_errors)
    
    # Check for common LaTeX issues
    latex_warnings = check_common_issues(content)
    warnings.extend(latex_warnings)
    
    # Check item counts are preserved (if applicable)
    # This is a basic check - more sophisticated validation possible
    item_warnings = check_item_structure(content)
    warnings.extend(item_warnings)
    
    # Optional: Attempt actual compilation
    if compile_check and not errors:
        compile_errors = attempt_compile(content)
        errors.extend(compile_errors)
    
    is_valid = len(errors) == 0
    
    if not is_valid:
        logger.warning(f"Validation failed with {len(errors)} errors")
    else:
        logger.info("Validation passed")
    
    return ValidationResult(
        is_valid=is_valid,
        errors=errors,
        warnings=warnings
    )


def check_balanced_braces(content: str) -> List[str]:
    """Check for balanced curly braces."""
    errors = []
    stack = []
    
    i = 0
    while i < len(content):
        char = content[i]
        
        # Skip escaped braces
        if i > 0 and content[i-1] == '\\':
            i += 1
            continue
        
        if char == '{':
            stack.append(i)
        elif char == '}':
            if not stack:
                line_num = content[:i].count('\n') + 1
                errors.append(f"Unmatched closing brace '}}' at line {line_num}")
            else:
                stack.pop()
        
        i += 1
    
    if stack:
        for pos in stack:
            line_num = content[:pos].count('\n') + 1
            errors.append(f"Unmatched opening brace '{{' at line {line_num}")
    
    return errors


def check_balanced_brackets(content: str) -> List[str]:
    """Check for balanced square brackets."""
    errors = []
    stack = []
    
    i = 0
    while i < len(content):
        char = content[i]
        
        # Skip escaped brackets
        if i > 0 and content[i-1] == '\\':
            i += 1
            continue
        
        if char == '[':
            stack.append(i)
        elif char == ']':
            if not stack:
                line_num = content[:i].count('\n') + 1
                errors.append(f"Unmatched closing bracket ']' at line {line_num}")
            else:
                stack.pop()
        
        i += 1
    
    if stack:
        for pos in stack:
            line_num = content[:pos].count('\n') + 1
            errors.append(f"Unmatched opening bracket '[' at line {line_num}")
    
    return errors


def check_common_issues(content: str) -> List[str]:
    """Check for common LaTeX issues."""
    warnings = []
    
    # Check for unescaped special characters in text
    # Note: This is a simplified check
    special_chars = ['%', '&', '#', '$', '_']
    
    lines = content.split('\n')
    for line_num, line in enumerate(lines, 1):
        # Skip comments
        if line.strip().startswith('%'):
            continue
        
        # Check for potentially problematic patterns
        if '\\begin{' in line and '\\end{' in line:
            warnings.append(f"Line {line_num}: Begin and end on same line may cause issues")
    
    # Check for double spaces (often unintentional)
    if '  ' in content and not re.search(r'\\hspace|\\quad|\\qquad', content):
        pass  # Don't warn about double spaces, they're often intentional
    
    return warnings


def check_item_structure(content: str) -> List[str]:
    """Check that \\item structures are valid."""
    warnings = []
    
    # Find all itemize/enumerate environments
    itemize_pattern = r'\\begin\{(itemize|enumerate)\}(.*?)\\end\{\1\}'
    matches = re.findall(itemize_pattern, content, re.DOTALL)
    
    for env_type, env_content in matches:
        item_count = env_content.count('\\item')
        if item_count == 0:
            warnings.append(f"Empty {env_type} environment found")
    
    return warnings


def attempt_compile(content: str) -> List[str]:
    """
    Attempt to compile the LaTeX content using pdflatex.
    
    Args:
        content: LaTeX content to compile
        
    Returns:
        List of compilation errors (empty if successful)
    """
    errors = []
    
    try:
        # Check if pdflatex is available
        result = subprocess.run(
            ['which', 'pdflatex'],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            logger.debug("pdflatex not available, skipping compile check")
            return []
        
        # Create temporary directory for compilation
        with tempfile.TemporaryDirectory() as tmpdir:
            tex_file = Path(tmpdir) / "test.tex"
            tex_file.write_text(content)
            
            result = subprocess.run(
                ['pdflatex', '-interaction=nonstopmode', '-halt-on-error', str(tex_file)],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                # Parse error from output
                error_lines = []
                for line in result.stdout.split('\n'):
                    if line.startswith('!') or 'error' in line.lower():
                        error_lines.append(line)
                
                if error_lines:
                    errors.append("LaTeX compilation failed: " + "; ".join(error_lines[:3]))
                else:
                    errors.append("LaTeX compilation failed (check log for details)")
                    
    except subprocess.TimeoutExpired:
        errors.append("LaTeX compilation timed out")
    except Exception as e:
        logger.debug(f"Compilation check failed: {e}")
    
    return errors


def compare_item_counts(original: str, modified: str) -> Tuple[bool, str]:
    """
    Compare item counts between original and modified content.
    
    Args:
        original: Original LaTeX content
        modified: Modified LaTeX content
        
    Returns:
        Tuple of (is_same, message)
    """
    original_items = original.count('\\item')
    modified_items = modified.count('\\item')
    
    if original_items != modified_items:
        return False, f"Item count changed from {original_items} to {modified_items}"
    
    return True, "Item counts match"

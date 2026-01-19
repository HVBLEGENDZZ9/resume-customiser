"""
Resume Loader Service
Handles loading and saving LaTeX resume files while preserving formatting.
"""
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def load_resume(path: str) -> str:
    """
    Load LaTeX resume from disk.
    
    Args:
        path: Path to the resume file
        
    Returns:
        The complete contents of the resume file
        
    Raises:
        FileNotFoundError: If resume file doesn't exist
        IOError: If file cannot be read
    """
    file_path = Path(path)
    
    if not file_path.exists():
        logger.error(f"Resume file not found: {path}")
        raise FileNotFoundError(f"Resume file not found: {path}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        logger.info(f"Successfully loaded resume from {path} ({len(content)} bytes)")
        return content
    except IOError as e:
        logger.error(f"Failed to read resume file: {e}")
        raise


def save_resume(path: str, content: str, backup: bool = True) -> None:
    """
    Save modified resume to disk, optionally creating a backup.
    
    Args:
        path: Path to save the resume to
        content: The resume content to save
        backup: Whether to create a backup of the existing file
        
    Raises:
        IOError: If file cannot be written
    """
    file_path = Path(path)
    
    # Create backup if requested and file exists
    if backup and file_path.exists():
        backup_path = file_path.with_suffix('.tex.backup')
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                original = f.read()
            with open(backup_path, 'w', encoding='utf-8') as f:
                f.write(original)
            logger.info(f"Created backup at {backup_path}")
        except IOError as e:
            logger.warning(f"Could not create backup: {e}")
    
    try:
        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        logger.info(f"Successfully saved resume to {path} ({len(content)} bytes)")
    except IOError as e:
        logger.error(f"Failed to save resume file: {e}")
        raise


def get_resume_backup(path: str) -> Optional[str]:
    """
    Retrieve the backup content if it exists.
    
    Args:
        path: Original resume path
        
    Returns:
        Backup content or None if no backup exists
    """
    backup_path = Path(path).with_suffix('.tex.backup')
    
    if backup_path.exists():
        try:
            with open(backup_path, 'r', encoding='utf-8') as f:
                return f.read()
        except IOError:
            return None
    return None


def restore_from_backup(path: str) -> bool:
    """
    Restore resume from backup.
    
    Args:
        path: Original resume path
        
    Returns:
        True if restoration successful, False otherwise
    """
    backup_content = get_resume_backup(path)
    
    if backup_content is not None:
        try:
            save_resume(path, backup_content, backup=False)
            logger.info(f"Restored resume from backup")
            return True
        except IOError:
            return False
    return False

#!/usr/bin/env python3

"""
Ignore pattern matching for .rpsignore files.

This module provides gitignore-like pattern matching for excluding files
from child-to-parent synchronization. Patterns are loaded from a .rpsignore
file located in the root of the child repository.

Pattern Syntax (gitignore-like):
- Empty lines and lines starting with # are ignored
- * matches any characters except /
- ** matches zero or more directories
- A trailing / matches directories only
- A leading / anchors the pattern to the root
- Patterns without leading / can match anywhere in the tree
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

LOG = logging.getLogger("rps.v2")
RPSIGNORE_FILENAME = ".rpsignore"


@dataclass
class IgnorePattern:
    """
    Represents a single parsed ignore pattern.
    
    Attributes:
        raw: The original pattern string from the file
        pattern: The compiled regex pattern for matching
        is_anchored: If True, pattern must match from the root
        is_dir_only: If True, pattern only matches directories
        is_negation: If True, this pattern negates previous matches (prefix !)
    """
    raw: str
    pattern: re.Pattern
    is_anchored: bool = False
    is_dir_only: bool = False
    is_negation: bool = False


def _compile_glob_to_regex(pattern_str: str) -> str:
    """
    Convert a gitignore-style glob pattern to a regex string.
    
    This handles:
    - **  -> matches zero or more directories
    - *   -> matches any characters except /
    - ?   -> matches any single character except /
    - Character classes [abc] are preserved
    - Special regex characters are escaped
    """
    result = []
    i = 0
    n = len(pattern_str)
    
    while i < n:
        c = pattern_str[i]
        
        if c == '*' and i + 1 < n and pattern_str[i + 1] == '*':
            # ** pattern
            if i + 2 < n and pattern_str[i + 2] == '/':
                # **/ - matches zero or more directories
                result.append('(?:.*/)?')
                i += 3
            elif i == 0 or pattern_str[i - 1] == '/':
                # /** at the end or ** at the start
                result.append('.*')
                i += 2
            else:
                # ** in the middle (treat as single *)
                result.append('[^/]*')
                i += 1
        elif c == '*':
            # Single * matches any characters except /
            result.append('[^/]*')
            i += 1
        elif c == '?':
            # ? matches any single character except /
            result.append('[^/]')
            i += 1
        elif c == '[':
            # Character class - find the closing ]
            j = i + 1
            while j < n and pattern_str[j] != ']':
                j += 1
            if j < n:
                result.append(pattern_str[i:j + 1])
                i = j + 1
            else:
                # No closing ], escape the [
                result.append('\\[')
                i += 1
        elif c in '.^$+{}|()\\':
            # Escape regex special characters
            result.append('\\' + c)
            i += 1
        elif c == '/':
            result.append('/')
            i += 1
        else:
            result.append(c)
            i += 1
    
    return ''.join(result)


def parse_ignore_pattern(line: str) -> Optional[IgnorePattern]:
    """
    Parse a single line from .rpsignore into an IgnorePattern.
    
    Returns None for empty lines, comments, or invalid patterns.
    """
    raw = line.strip()
    
    # Skip empty lines and comments
    if not raw or raw.startswith('#'):
        return None
    
    # Check for negation pattern (prefix !)
    is_negation = raw.startswith('!')
    if is_negation:
        raw = raw[1:]
    
    if not raw:
        return None
    
    # Check for directory-only pattern (trailing /)
    is_dir_only = raw.endswith('/')
    if is_dir_only:
        raw = raw[:-1]
    
    # Determine anchoring using gitignore rules:
    #   - Explicit leading /      → anchored to root; strip the /
    #   - / present in the middle → implicitly anchored to root
    #   - Pattern starts with **  → NOT anchored (explicit "any depth" wildcard)
    #   - No / at all             → not anchored; matches anywhere in the tree
    is_anchored = False
    if raw.startswith('/'):
        is_anchored = True
        raw = raw[1:]
    elif '/' in raw and not raw.startswith('**'):
        # e.g. "scripts/rps/" has / in the middle → root-anchored
        is_anchored = True

    if not raw:
        return None

    # Convert glob to regex
    regex_str = _compile_glob_to_regex(raw)

    # Build the full regex pattern
    if is_anchored:
        # Must match from the repository root
        pattern_str = '^' + regex_str
    else:
        # Can match at any depth (filename-only or **/ patterns)
        pattern_str = '(?:^|.*/)' + regex_str

    # Require a path-component boundary after the match (/ or end-of-string)
    pattern_str += '(?:/|$)'
    
    try:
        compiled = re.compile(pattern_str)
    except re.error as e:
        LOG.warning("Invalid ignore pattern '%s': %s", line, e)
        return None
    
    return IgnorePattern(
        raw=line.strip(),
        pattern=compiled,
        is_anchored=is_anchored,
        is_dir_only=is_dir_only,
        is_negation=is_negation,
    )


@dataclass
class RpsIgnoreMatcher:
    """
    Matcher for .rpsignore patterns.
    
    Loads patterns from a .rpsignore file and provides efficient matching
    against relative paths from the child repository root.
    
    Attributes:
        patterns: List of parsed ignore patterns
        ignore_file_path: Path to the loaded .rpsignore file (if any)
    """
    patterns: List[IgnorePattern] = field(default_factory=list)
    ignore_file_path: Optional[Path] = None
    
    @classmethod
    def from_child_repo(cls, child_repo: Path) -> "RpsIgnoreMatcher":
        """
        Load .rpsignore from the child repository root.
        
        Returns an empty matcher if the file doesn't exist or is empty.
        """
        ignore_file = child_repo / RPSIGNORE_FILENAME
        
        if not ignore_file.exists():
            LOG.debug("No .rpsignore file found at %s", ignore_file)
            return cls(patterns=[], ignore_file_path=None)
        
        if not ignore_file.is_file():
            LOG.warning(".rpsignore path exists but is not a file: %s", ignore_file)
            return cls(patterns=[], ignore_file_path=None)
        
        try:
            content = ignore_file.read_text(encoding='utf-8')
        except OSError as e:
            LOG.warning("Failed to read .rpsignore file %s: %s", ignore_file, e)
            return cls(patterns=[], ignore_file_path=None)
        
        patterns: List[IgnorePattern] = []
        line_count = 0
        
        for line in content.splitlines():
            line_count += 1
            pattern = parse_ignore_pattern(line)
            if pattern is not None:
                patterns.append(pattern)
        
        LOG.info(
            "Loaded %s ignore patterns from %s (%s lines total)",
            len(patterns),
            ignore_file,
            line_count,
        )
        
        return cls(patterns=patterns, ignore_file_path=ignore_file)
    
    def is_empty(self) -> bool:
        """Check if no patterns are loaded."""
        return len(self.patterns) == 0
    
    def should_ignore(self, relpath: Path, is_directory: bool = False) -> Tuple[bool, Optional[str]]:
        """
        Check if a relative path should be ignored.

        Args:
            relpath: Relative path from the child repository root
            is_directory: Whether the path is a directory

        Returns:
            Tuple of (should_ignore, matched_pattern_raw)
            - should_ignore: True if the path should be excluded
            - matched_pattern_raw: The raw pattern that matched (for logging)
        """
        if not self.patterns:
            return False, None

        # Normalize the path to use forward slashes for matching
        path_str = str(relpath.as_posix())

        # Track the last matched pattern (for negation support)
        ignored = False
        matched_pattern = None

        for pattern in self.patterns:
            matched = False

            if pattern.is_dir_only:
                if is_directory:
                    # Match the directory itself (append trailing slash for dir-only patterns)
                    matched = bool(pattern.pattern.search(path_str + '/'))
                else:
                    # For files: check if any ancestor directory matches the pattern.
                    # e.g. pattern "build/" must exclude files like "build/output.js".
                    parts = relpath.parts
                    for depth in range(1, len(parts)):
                        ancestor = '/'.join(parts[:depth]) + '/'
                        if pattern.pattern.search(ancestor):
                            matched = True
                            break
            else:
                # Non-dir-only patterns match both files and directories
                candidates = [path_str]
                if is_directory:
                    candidates.append(path_str + '/')
                matched = any(bool(pattern.pattern.search(c)) for c in candidates)

            if matched:
                if pattern.is_negation:
                    ignored = False
                    matched_pattern = None
                else:
                    ignored = True
                    matched_pattern = pattern.raw

        return ignored, matched_pattern
    
    def should_ignore_file(self, relpath: Path) -> Tuple[bool, Optional[str]]:
        """Check if a file path should be ignored."""
        return self.should_ignore(relpath, is_directory=False)
    
    def should_ignore_directory(self, relpath: Path) -> Tuple[bool, Optional[str]]:
        """Check if a directory path should be ignored."""
        return self.should_ignore(relpath, is_directory=True)
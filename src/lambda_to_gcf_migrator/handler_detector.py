"""AWS Lambda handler detection and signature mapping."""

import re
from dataclasses import dataclass
from typing import Optional
from enum import Enum


class HandlerType(Enum):
    """Types of AWS Lambda handlers."""
    REQUEST_HANDLER = "RequestHandler"
    REQUEST_STREAM_HANDLER = "RequestStreamHandler"
    SIMPLE_HANDLER = "SimpleHandler"
    UNKNOWN = "Unknown"


@dataclass
class LambdaHandler:
    """Represents a detected Lambda handler."""
    class_name: str
    method_name: str
    handler_type: HandlerType
    input_type: Optional[str] = None
    output_type: Optional[str] = None
    package_name: Optional[str] = None

    def to_gcf_entry_point(self) -> str:
        """Generate GCP Cloud Function entry point signature."""
        if self.package_name:
            return f"{self.package_name}.{self.class_name}"
        return self.class_name


class HandlerDetector:
    """Detects AWS Lambda handlers in Java source code."""

    # Patterns for detecting Lambda handlers
    REQUEST_HANDLER_PATTERN = re.compile(
        r'class\s+(\w+)\s+implements\s+RequestHandler\s*<\s*([\w<>,\s]+)\s*,\s*([\w<>,\s]+)\s*>',
        re.MULTILINE
    )
    STREAM_HANDLER_PATTERN = re.compile(
        r'class\s+(\w+)\s+implements\s+RequestStreamHandler',
        re.MULTILINE
    )
    SIMPLE_HANDLER_PATTERN = re.compile(
        r'public\s+(?:static\s+)?([\w<>,\s]+)\s+(\w+)\s*\(\s*(?:InputStream|OutputStream|Context|[\w<>,\s]+)\s+\w+',
        re.MULTILINE
    )
    PACKAGE_PATTERN = re.compile(
        r'package\s+([\w.]+)\s*;',
        re.MULTILINE
    )
    HANDLE_REQUEST_PATTERN = re.compile(
        r'public\s+([\w<>,\s]+)\s+handleRequest\s*\(',
        re.MULTILINE
    )

    def __init__(self):
        self.handlers: list[LambdaHandler] = []

    def detect(self, java_source: str) -> list[LambdaHandler]:
        """Detect Lambda handlers in Java source code.
        
        Args:
            java_source: Java source code as string
            
        Returns:
            List of detected LambdaHandler objects
            
        Raises:
            ValueError: If java_source is None or empty
        """
        if java_source is None:
            raise ValueError("Java source code cannot be None")
        
        if not java_source.strip():
            return []
        
        self.handlers = []
        package_name = self._extract_package(java_source)

        # Check for RequestHandler implementation
        self._detect_request_handlers(java_source, package_name)

        # Check for RequestStreamHandler implementation
        self._detect_stream_handlers(java_source, package_name)

        # Check for simple handler methods if no interface handlers found
        if not self.handlers:
            self._detect_simple_handlers(java_source, package_name)

        return self.handlers

    def _extract_package(self, java_source: str) -> Optional[str]:
        """Extract package name from Java source."""
        match = self.PACKAGE_PATTERN.search(java_source)
        return match.group(1) if match else None

    def _detect_request_handlers(self, java_source: str, package_name: Optional[str]) -> None:
        """Detect RequestHandler implementations."""
        for match in self.REQUEST_HANDLER_PATTERN.finditer(java_source):
            class_name = match.group(1)
            input_type = self._clean_type(match.group(2))
            output_type = self._clean_type(match.group(3))

            handler = LambdaHandler(
                class_name=class_name,
                method_name="handleRequest",
                handler_type=HandlerType.REQUEST_HANDLER,
                input_type=input_type,
                output_type=output_type,
                package_name=package_name
            )
            self.handlers.append(handler)

    def _detect_stream_handlers(self, java_source: str, package_name: Optional[str]) -> None:
        """Detect RequestStreamHandler implementations."""
        for match in self.STREAM_HANDLER_PATTERN.finditer(java_source):
            class_name = match.group(1)

            handler = LambdaHandler(
                class_name=class_name,
                method_name="handleRequest",
                handler_type=HandlerType.REQUEST_STREAM_HANDLER,
                input_type="InputStream",
                output_type="OutputStream",
                package_name=package_name
            )
            self.handlers.append(handler)

    def _detect_simple_handlers(self, java_source: str, package_name: Optional[str]) -> None:
        """Detect simple handler methods with Context parameter."""
        # Look for methods that take a Context parameter
        context_method_pattern = re.compile(
            r'public\s+(?:static\s+)?([\w<>,\s]+)\s+(\w+)\s*\([^)]*Context\s+\w+[^)]*\)',
            re.MULTILINE
        )
        
        class_pattern = re.compile(r'class\s+(\w+)', re.MULTILINE)
        class_match = class_pattern.search(java_source)
        class_name = class_match.group(1) if class_match else "UnknownClass"

        for match in context_method_pattern.finditer(java_source):
            return_type = self._clean_type(match.group(1))
            method_name = match.group(2)

            # Skip common non-handler methods
            if method_name in ('toString', 'equals', 'hashCode', 'main'):
                continue

            handler = LambdaHandler(
                class_name=class_name,
                method_name=method_name,
                handler_type=HandlerType.SIMPLE_HANDLER,
                output_type=return_type,
                package_name=package_name
            )
            self.handlers.append(handler)

    def _clean_type(self, type_str: str) -> str:
        """Clean up type string by removing extra whitespace."""
        if type_str is None:
            return "Object"
        return ' '.join(type_str.split())


def detect_handlers(java_source: str) -> list[LambdaHandler]:
    """Convenience function to detect handlers in Java source.
    
    Args:
        java_source: Java source code as string
        
    Returns:
        List of detected LambdaHandler objects
    """
    detector = HandlerDetector()
    return detector.detect(java_source)

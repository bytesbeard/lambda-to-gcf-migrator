"""AWS Lambda handler detection and signature mapping module."""

import re
from dataclasses import dataclass
from typing import Optional
from enum import Enum


class HandlerType(Enum):
    """Types of AWS Lambda handlers."""
    REQUEST_HANDLER = "RequestHandler"
    REQUEST_STREAM_HANDLER = "RequestStreamHandler"
    SIMPLE_HANDLER = "SimpleHandler"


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
        """Convert to GCF entry point format."""
        if self.package_name:
            return f"{self.package_name}.{self.class_name}"
        return self.class_name


class HandlerDetector:
    """Detects and analyzes AWS Lambda handler signatures in Java code."""

    # Fixed regex patterns for handler detection
    IMPLEMENTS_PATTERN = re.compile(
        r'class\s+(\w+)\s+implements\s+RequestHandler\s*<\s*([\w<>,\s]+)\s*,\s*([\w<>,\s]+)\s*>',
        re.MULTILINE
    )
    
    STREAM_HANDLER_PATTERN = re.compile(
        r'class\s+(\w+)\s+implements\s+RequestStreamHandler',
        re.MULTILINE
    )
    
    SIMPLE_HANDLER_PATTERN = re.compile(
        r'public\s+(?:static\s+)?([\w<>,\s]+)\s+handleRequest\s*\(\s*([\w<>,\s]+)\s+\w+\s*,\s*Context\s+\w+\s*\)',
        re.MULTILINE
    )
    
    PACKAGE_PATTERN = re.compile(
        r'^\s*package\s+([\w.]+)\s*;',
        re.MULTILINE
    )

    CLASS_NAME_PATTERN = re.compile(
        r'(?:public\s+)?class\s+(\w+)',
        re.MULTILINE
    )

    def __init__(self):
        """Initialize the handler detector."""
        self._handlers: list[LambdaHandler] = []

    def detect_handlers(self, java_source: str) -> list[LambdaHandler]:
        """Detect all Lambda handlers in the given Java source code.
        
        Args:
            java_source: Java source code as a string
            
        Returns:
            List of detected LambdaHandler objects
            
        Raises:
            ValueError: If java_source is empty or None
        """
        if not java_source or not java_source.strip():
            raise ValueError("Java source code cannot be empty")
        
        self._handlers = []
        package_name = self._extract_package(java_source)
        
        # Detect RequestHandler implementations
        self._detect_request_handlers(java_source, package_name)
        
        # Detect RequestStreamHandler implementations
        self._detect_stream_handlers(java_source, package_name)
        
        # Detect simple handler methods (fallback)
        if not self._handlers:
            self._detect_simple_handlers(java_source, package_name)
        
        return self._handlers

    def _extract_package(self, java_source: str) -> Optional[str]:
        """Extract package name from Java source."""
        match = self.PACKAGE_PATTERN.search(java_source)
        return match.group(1) if match else None

    def _extract_class_name(self, java_source: str) -> Optional[str]:
        """Extract the main class name from Java source."""
        match = self.CLASS_NAME_PATTERN.search(java_source)
        return match.group(1) if match else None

    def _detect_request_handlers(self, java_source: str, package_name: Optional[str]) -> None:
        """Detect classes implementing RequestHandler interface."""
        for match in self.IMPLEMENTS_PATTERN.finditer(java_source):
            class_name = match.group(1)
            input_type = match.group(2).strip()
            output_type = match.group(3).strip()
            
            handler = LambdaHandler(
                class_name=class_name,
                method_name="handleRequest",
                handler_type=HandlerType.REQUEST_HANDLER,
                input_type=input_type,
                output_type=output_type,
                package_name=package_name
            )
            self._handlers.append(handler)

    def _detect_stream_handlers(self, java_source: str, package_name: Optional[str]) -> None:
        """Detect classes implementing RequestStreamHandler interface."""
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
            self._handlers.append(handler)

    def _detect_simple_handlers(self, java_source: str, package_name: Optional[str]) -> None:
        """Detect simple handleRequest methods without interface implementation."""
        class_name = self._extract_class_name(java_source)
        if not class_name:
            return
            
        for match in self.SIMPLE_HANDLER_PATTERN.finditer(java_source):
            output_type = match.group(1).strip()
            input_type = match.group(2).strip()
            
            handler = LambdaHandler(
                class_name=class_name,
                method_name="handleRequest",
                handler_type=HandlerType.SIMPLE_HANDLER,
                input_type=input_type,
                output_type=output_type,
                package_name=package_name
            )
            self._handlers.append(handler)

    def map_to_gcf_signature(self, handler: LambdaHandler) -> dict:
        """Map a Lambda handler to GCF function signature.
        
        Args:
            handler: LambdaHandler object to map
            
        Returns:
            Dictionary containing GCF function configuration
            
        Raises:
            ValueError: If handler is None
        """
        if handler is None:
            raise ValueError("Handler cannot be None")
            
        gcf_config = {
            "entry_point": handler.to_gcf_entry_point(),
            "function_name": self._to_function_name(handler.class_name),
            "runtime": "java17",
            "trigger_type": self._infer_trigger_type(handler),
            "original_handler_type": handler.handler_type.value
        }
        
        return gcf_config

    def _to_function_name(self, class_name: str) -> str:
        """Convert class name to GCF function name (kebab-case)."""
        if not class_name:
            return "unnamed-function"
        # Insert hyphen before uppercase letters and convert to lowercase
        result = re.sub(r'(?<!^)(?=[A-Z])', '-', class_name).lower()
        return result

    def _infer_trigger_type(self, handler: LambdaHandler) -> str:
        """Infer the GCF trigger type based on handler input type."""
        if not handler.input_type:
            return "http"
            
        input_lower = handler.input_type.lower()
        
        if "apigat" in input_lower or "request" in input_lower:
            return "http"
        elif "s3" in input_lower:
            return "google.cloud.storage"
        elif "sns" in input_lower or "sqs" in input_lower:
            return "google.cloud.pubsub"
        elif "dynamodb" in input_lower:
            return "google.cloud.firestore"
        elif "schedule" in input_lower or "cloudwatch" in input_lower:
            return "google.cloud.scheduler"
        else:
            return "http"

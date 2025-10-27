"""AWS Lambda handler signature detection and parsing module."""

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class LambdaHandlerType(Enum):
    """Types of AWS Lambda handler signatures."""
    REQUEST_HANDLER = "RequestHandler"
    REQUEST_STREAM_HANDLER = "RequestStreamHandler"
    SIMPLE_HANDLER = "SimpleHandler"
    UNKNOWN = "Unknown"


@dataclass
class HandlerSignature:
    """Represents a detected Lambda handler signature."""
    class_name: str
    method_name: str
    handler_type: LambdaHandlerType
    input_type: Optional[str] = None
    output_type: Optional[str] = None
    package_name: Optional[str] = None
    
    @property
    def full_handler_path(self) -> str:
        """Return the full handler path as used in Lambda configuration."""
        if self.package_name:
            return f"{self.package_name}.{self.class_name}::{self.method_name}"
        return f"{self.class_name}::{self.method_name}"


class HandlerDetector:
    """Detects and parses AWS Lambda handler signatures from Java source code."""
    
    # Regex patterns for detecting Lambda handlers
    PATTERNS = {
        'package': r'package\s+([\w.]+)\s*;',
        'class_declaration': r'public\s+class\s+(\w+)',
        'implements_request_handler': r'implements\s+RequestHandler\s*<\s*([\w<>,\s]+)\s*,\s*([\w<>,\s]+)\s*>',
        'implements_request_stream_handler': r'implements\s+RequestStreamHandler',
        'handler_method': r'public\s+([\w<>,\s]+)\s+handleRequest\s*\(([^)]+)\)',
        'lambda_handler_annotation': r'@LambdaHandler',
    }
    
    def __init__(self):
        self._compiled_patterns = {
            name: re.compile(pattern, re.MULTILINE | re.DOTALL)
            for name, pattern in self.PATTERNS.items()
        }
    
    def detect_handler(self, java_source: str) -> Optional[HandlerSignature]:
        """Detect Lambda handler signature from Java source code.
        
        Args:
            java_source: The Java source code to analyze.
            
        Returns:
            HandlerSignature if a handler is detected, None otherwise.
        """
        package_name = self._extract_package(java_source)
        class_name = self._extract_class_name(java_source)
        
        if not class_name:
            return None
        
        # Check for RequestHandler implementation
        handler_type, input_type, output_type = self._detect_handler_type(java_source)
        
        if handler_type == LambdaHandlerType.UNKNOWN:
            # Try to detect from method signature alone
            method_info = self._extract_handler_method(java_source)
            if method_info:
                return HandlerSignature(
                    class_name=class_name,
                    method_name="handleRequest",
                    handler_type=LambdaHandlerType.SIMPLE_HANDLER,
                    input_type=method_info.get('input_type'),
                    output_type=method_info.get('output_type'),
                    package_name=package_name
                )
            return None
        
        return HandlerSignature(
            class_name=class_name,
            method_name="handleRequest",
            handler_type=handler_type,
            input_type=input_type,
            output_type=output_type,
            package_name=package_name
        )
    
    def _extract_package(self, java_source: str) -> Optional[str]:
        """Extract package name from Java source."""
        match = self._compiled_patterns['package'].search(java_source)
        return match.group(1) if match else None
    
    def _extract_class_name(self, java_source: str) -> Optional[str]:
        """Extract class name from Java source."""
        match = self._compiled_patterns['class_declaration'].search(java_source)
        return match.group(1) if match else None
    
    def _detect_handler_type(self, java_source: str) -> tuple:
        """Detect the type of Lambda handler and extract type parameters.
        
        Returns:
            Tuple of (handler_type, input_type, output_type)
        """
        # Check for RequestHandler<Input, Output>
        match = self._compiled_patterns['implements_request_handler'].search(java_source)
        if match:
            input_type = match.group(1).strip()
            output_type = match.group(2).strip()
            return (LambdaHandlerType.REQUEST_HANDLER, input_type, output_type)
        
        # Check for RequestStreamHandler
        if self._compiled_patterns['implements_request_stream_handler'].search(java_source):
            return (LambdaHandlerType.REQUEST_STREAM_HANDLER, "InputStream", "OutputStream")
        
        return (LambdaHandlerType.UNKNOWN, None, None)
    
    def _extract_handler_method(self, java_source: str) -> Optional[dict]:
        """Extract handler method signature details."""
        match = self._compiled_patterns['handler_method'].search(java_source)
        if not match:
            return None
        
        return_type = match.group(1).strip()
        params = match.group(2).strip()
        
        # Parse parameters to extract input type
        input_type = None
        param_parts = params.split(',')
        if param_parts:
            first_param = param_parts[0].strip()
            type_parts = first_param.rsplit(' ', 1)
            if len(type_parts) >= 1:
                input_type = type_parts[0].strip()
        
        return {
            'output_type': return_type,
            'input_type': input_type
        }
    
    def get_gcp_entry_point_suggestion(self, signature: HandlerSignature) -> str:
        """Suggest a GCP Cloud Function entry point based on the Lambda handler.
        
        Args:
            signature: The detected Lambda handler signature.
            
        Returns:
            Suggested GCP entry point string.
        """
        if signature.package_name:
            return f"{signature.package_name}.{signature.class_name}"
        return signature.class_name

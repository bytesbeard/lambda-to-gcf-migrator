"""AWS Lambda handler signature detection and mapping to GCP Cloud Functions."""

import re
from dataclasses import dataclass
from typing import Optional
from pathlib import Path


@dataclass
class LambdaHandler:
    """Represents a detected AWS Lambda handler."""
    class_name: str
    method_name: str
    input_type: Optional[str]
    output_type: Optional[str]
    context_param: bool
    file_path: str
    implements_interface: Optional[str] = None


@dataclass
class GCFEntryPoint:
    """Represents a GCP Cloud Function entry point."""
    class_name: str
    function_type: str  # 'http' or 'background'
    trigger_type: Optional[str]
    method_signature: str


class HandlerDetectionError(Exception):
    """Raised when handler detection fails."""
    pass


class HandlerDetector:
    """Detects AWS Lambda handlers in Java source files."""
    
    # Lambda handler interfaces
    LAMBDA_INTERFACES = [
        'RequestHandler',
        'RequestStreamHandler',
    ]
    
    # Common Lambda handler method pattern
    HANDLER_METHOD_PATTERN = re.compile(
        r'public\s+(?P<return_type>[\w<>,\s]+)\s+'
        r'handleRequest\s*\(\s*'
        r'(?P<params>[^)]+)\s*\)',
        re.MULTILINE
    )
    
    # Class declaration pattern
    CLASS_PATTERN = re.compile(
        r'public\s+class\s+(?P<class_name>\w+)'
        r'(?:\s+implements\s+(?P<interfaces>[\w<>,\s]+))?',
        re.MULTILINE
    )
    
    def __init__(self):
        self._detected_handlers: list[LambdaHandler] = []
    
    def detect_handlers(self, java_source: str, file_path: str = "unknown") -> list[LambdaHandler]:
        """Detect Lambda handlers in Java source code.
        
        Args:
            java_source: The Java source code to analyze
            file_path: Path to the source file for error reporting
            
        Returns:
            List of detected LambdaHandler objects
            
        Raises:
            HandlerDetectionError: If source code cannot be parsed
        """
        if not java_source or not java_source.strip():
            raise HandlerDetectionError(
                f"Empty or whitespace-only source provided for {file_path}"
            )
        
        handlers = []
        
        # Find all class declarations
        class_matches = list(self.CLASS_PATTERN.finditer(java_source))
        
        if not class_matches:
            # Not necessarily an error - file might not contain classes
            return handlers
        
        for class_match in class_matches:
            class_name = class_match.group('class_name')
            interfaces_str = class_match.group('interfaces') or ''
            
            # Check if implements Lambda interface
            implements_lambda = None
            for interface in self.LAMBDA_INTERFACES:
                if interface in interfaces_str:
                    implements_lambda = interface
                    break
            
            # Find handleRequest methods
            handler_matches = list(self.HANDLER_METHOD_PATTERN.finditer(java_source))
            
            for handler_match in handler_matches:
                return_type = handler_match.group('return_type').strip()
                params_str = handler_match.group('params').strip()
                
                try:
                    input_type, has_context = self._parse_parameters(params_str)
                except ValueError as e:
                    raise HandlerDetectionError(
                        f"Failed to parse handler parameters in {file_path}: {e}"
                    )
                
                handler = LambdaHandler(
                    class_name=class_name,
                    method_name='handleRequest',
                    input_type=input_type,
                    output_type=return_type if return_type != 'void' else None,
                    context_param=has_context,
                    file_path=file_path,
                    implements_interface=implements_lambda
                )
                handlers.append(handler)
        
        self._detected_handlers.extend(handlers)
        return handlers
    
    def _parse_parameters(self, params_str: str) -> tuple[Optional[str], bool]:
        """Parse handler method parameters.
        
        Args:
            params_str: The parameter string from the method signature
            
        Returns:
            Tuple of (input_type, has_context)
            
        Raises:
            ValueError: If parameters cannot be parsed
        """
        if not params_str.strip():
            raise ValueError("Empty parameter list")
        
        # Split parameters by comma, handling generic types
        params = self._split_parameters(params_str)
        
        if len(params) == 0:
            raise ValueError("No parameters found in handler method")
        
        input_type = None
        has_context = False
        
        for param in params:
            param = param.strip()
            if not param:
                continue
                
            # Check for Context parameter
            if 'Context' in param:
                has_context = True
            elif 'InputStream' in param:
                input_type = 'InputStream'
            elif 'OutputStream' in param:
                continue  # Output stream, not input
            else:
                # Extract the type (first word or generic type)
                type_match = re.match(r'([\w<>,\s]+)\s+\w+$', param)
                if type_match:
                    input_type = type_match.group(1).strip()
        
        return input_type, has_context
    
    def _split_parameters(self, params_str: str) -> list[str]:
        """Split parameter string handling nested generics.
        
        Args:
            params_str: The parameter string to split
            
        Returns:
            List of individual parameter strings
        """
        params = []
        current = []
        depth = 0
        
        for char in params_str:
            if char == '<':
                depth += 1
                current.append(char)
            elif char == '>':
                depth -= 1
                current.append(char)
            elif char == ',' and depth == 0:
                params.append(''.join(current))
                current = []
            else:
                current.append(char)
        
        if current:
            params.append(''.join(current))
        
        return params
    
    def map_to_gcf(self, handler: LambdaHandler) -> GCFEntryPoint:
        """Map a Lambda handler to a GCF entry point.
        
        Args:
            handler: The Lambda handler to map
            
        Returns:
            Corresponding GCF entry point configuration
        """
        # Determine function type based on handler signature
        if handler.implements_interface == 'RequestStreamHandler':
            function_type = 'http'
            trigger_type = 'http'
            method_signature = self._generate_http_signature(handler)
        elif handler.input_type and 'APIGateway' in handler.input_type:
            function_type = 'http'
            trigger_type = 'http'
            method_signature = self._generate_http_signature(handler)
        else:
            function_type = 'background'
            trigger_type = self._infer_trigger_type(handler)
            method_signature = self._generate_background_signature(handler)
        
        return GCFEntryPoint(
            class_name=handler.class_name,
            function_type=function_type,
            trigger_type=trigger_type,
            method_signature=method_signature
        )
    
    def _generate_http_signature(self, handler: LambdaHandler) -> str:
        """Generate GCF HTTP function signature."""
        return f"public void service(HttpRequest request, HttpResponse response) throws Exception"
    
    def _generate_background_signature(self, handler: LambdaHandler) -> str:
        """Generate GCF background function signature."""
        event_type = handler.input_type or 'String'
        return f"public void accept({event_type} event, Context context)"
    
    def _infer_trigger_type(self, handler: LambdaHandler) -> Optional[str]:
        """Infer GCF trigger type from Lambda input type."""
        if not handler.input_type:
            return None
        
        input_lower = handler.input_type.lower()
        
        if 's3' in input_lower:
            return 'google.storage.object.finalize'
        elif 'sns' in input_lower or 'sqs' in input_lower:
            return 'google.pubsub.topic.publish'
        elif 'dynamodb' in input_lower:
            return 'google.firestore.document.write'
        elif 'scheduled' in input_lower or 'cloudwatch' in input_lower:
            return 'google.pubsub.topic.publish'  # Cloud Scheduler via Pub/Sub
        
        return None
    
    def get_all_detected_handlers(self) -> list[LambdaHandler]:
        """Return all handlers detected so far."""
        return self._detected_handlers.copy()
    
    def clear(self) -> None:
        """Clear detected handlers."""
        self._detected_handlers.clear()

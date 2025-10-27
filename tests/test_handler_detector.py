"""Tests for the handler detector module."""

import pytest
from lambda_to_gcf_migrator.handler_detector import (
    HandlerDetector,
    HandlerSignature,
    LambdaHandlerType,
)


class TestHandlerDetector:
    """Test cases for HandlerDetector class."""
    
    @pytest.fixture
    def detector(self):
        return HandlerDetector()
    
    def test_detect_request_handler(self, detector):
        """Test detection of RequestHandler implementation."""
        java_source = '''
        package com.example.lambda;
        
        import com.amazonaws.services.lambda.runtime.Context;
        import com.amazonaws.services.lambda.runtime.RequestHandler;
        
        public class MyHandler implements RequestHandler<Map<String, Object>, String> {
            @Override
            public String handleRequest(Map<String, Object> input, Context context) {
                return "Hello, World!";
            }
        }
        '''
        
        signature = detector.detect_handler(java_source)
        
        assert signature is not None
        assert signature.class_name == "MyHandler"
        assert signature.handler_type == LambdaHandlerType.REQUEST_HANDLER
        assert signature.input_type == "Map<String, Object>"
        assert signature.output_type == "String"
        assert signature.package_name == "com.example.lambda"
    
    def test_detect_request_stream_handler(self, detector):
        """Test detection of RequestStreamHandler implementation."""
        java_source = '''
        package com.example.stream;
        
        import com.amazonaws.services.lambda.runtime.RequestStreamHandler;
        
        public class StreamHandler implements RequestStreamHandler {
            @Override
            public void handleRequest(InputStream input, OutputStream output, Context context) {
                // Process stream
            }
        }
        '''
        
        signature = detector.detect_handler(java_source)
        
        assert signature is not None
        assert signature.class_name == "StreamHandler"
        assert signature.handler_type == LambdaHandlerType.REQUEST_STREAM_HANDLER
        assert signature.package_name == "com.example.stream"
    
    def test_detect_simple_handler(self, detector):
        """Test detection of simple handler without interface."""
        java_source = '''
        package com.example.simple;
        
        public class SimpleHandler {
            public String handleRequest(String input, Context context) {
                return input.toUpperCase();
            }
        }
        '''
        
        signature = detector.detect_handler(java_source)
        
        assert signature is not None
        assert signature.class_name == "SimpleHandler"
        assert signature.handler_type == LambdaHandlerType.SIMPLE_HANDLER
        assert signature.input_type == "String"
        assert signature.output_type == "String"
    
    def test_no_handler_detected(self, detector):
        """Test that non-handler classes return None."""
        java_source = '''
        package com.example.util;
        
        public class UtilityClass {
            public String processData(String data) {
                return data;
            }
        }
        '''
        
        signature = detector.detect_handler(java_source)
        assert signature is None
    
    def test_full_handler_path(self, detector):
        """Test the full handler path generation."""
        signature = HandlerSignature(
            class_name="MyHandler",
            method_name="handleRequest",
            handler_type=LambdaHandlerType.REQUEST_HANDLER,
            package_name="com.example.lambda"
        )
        
        assert signature.full_handler_path == "com.example.lambda.MyHandler::handleRequest"
    
    def test_gcp_entry_point_suggestion(self, detector):
        """Test GCP entry point suggestion generation."""
        signature = HandlerSignature(
            class_name="MyHandler",
            method_name="handleRequest",
            handler_type=LambdaHandlerType.REQUEST_HANDLER,
            package_name="com.example.lambda"
        )
        
        entry_point = detector.get_gcp_entry_point_suggestion(signature)
        assert entry_point == "com.example.lambda.MyHandler"

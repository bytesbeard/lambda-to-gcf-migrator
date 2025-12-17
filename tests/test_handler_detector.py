"""Tests for the handler detector module."""

import pytest
from lambda_to_gcf_migrator.handler_detector import (
    HandlerDetector,
    HandlerType,
    LambdaHandler,
    detect_handlers
)


class TestHandlerDetector:
    """Test cases for HandlerDetector class."""

    def test_detect_request_handler(self):
        """Test detection of RequestHandler implementation."""
        java_source = '''
        package com.example.lambda;
        
        import com.amazonaws.services.lambda.runtime.RequestHandler;
        import com.amazonaws.services.lambda.runtime.Context;
        
        public class MyHandler implements RequestHandler<String, String> {
            @Override
            public String handleRequest(String input, Context context) {
                return "Hello, " + input;
            }
        }
        '''
        
        detector = HandlerDetector()
        handlers = detector.detect(java_source)
        
        assert len(handlers) == 1
        assert handlers[0].class_name == "MyHandler"
        assert handlers[0].method_name == "handleRequest"
        assert handlers[0].handler_type == HandlerType.REQUEST_HANDLER
        assert handlers[0].input_type == "String"
        assert handlers[0].output_type == "String"
        assert handlers[0].package_name == "com.example.lambda"

    def test_detect_stream_handler(self):
        """Test detection of RequestStreamHandler implementation."""
        java_source = '''
        package com.example.lambda;
        
        import com.amazonaws.services.lambda.runtime.RequestStreamHandler;
        
        public class StreamHandler implements RequestStreamHandler {
            @Override
            public void handleRequest(InputStream input, OutputStream output, Context context) {
                // Handle stream
            }
        }
        '''
        
        detector = HandlerDetector()
        handlers = detector.detect(java_source)
        
        assert len(handlers) == 1
        assert handlers[0].class_name == "StreamHandler"
        assert handlers[0].handler_type == HandlerType.REQUEST_STREAM_HANDLER

    def test_detect_simple_handler(self):
        """Test detection of simple handler method with Context."""
        java_source = '''
        package com.example;
        
        public class SimpleFunction {
            public String processEvent(Map<String, Object> event, Context context) {
                return "processed";
            }
        }
        '''
        
        detector = HandlerDetector()
        handlers = detector.detect(java_source)
        
        assert len(handlers) == 1
        assert handlers[0].class_name == "SimpleFunction"
        assert handlers[0].method_name == "processEvent"
        assert handlers[0].handler_type == HandlerType.SIMPLE_HANDLER

    def test_gcf_entry_point_with_package(self):
        """Test GCF entry point generation with package."""
        handler = LambdaHandler(
            class_name="MyHandler",
            method_name="handleRequest",
            handler_type=HandlerType.REQUEST_HANDLER,
            package_name="com.example.lambda"
        )
        
        assert handler.to_gcf_entry_point() == "com.example.lambda.MyHandler"

    def test_gcf_entry_point_without_package(self):
        """Test GCF entry point generation without package."""
        handler = LambdaHandler(
            class_name="MyHandler",
            method_name="handleRequest",
            handler_type=HandlerType.REQUEST_HANDLER
        )
        
        assert handler.to_gcf_entry_point() == "MyHandler"

    def test_detect_complex_generic_types(self):
        """Test detection with complex generic types."""
        java_source = '''
        package com.example;
        
        public class ComplexHandler implements RequestHandler<Map<String, Object>, APIGatewayProxyResponseEvent> {
            @Override
            public APIGatewayProxyResponseEvent handleRequest(Map<String, Object> input, Context context) {
                return new APIGatewayProxyResponseEvent();
            }
        }
        '''
        
        detector = HandlerDetector()
        handlers = detector.detect(java_source)
        
        assert len(handlers) == 1
        assert "Map" in handlers[0].input_type
        assert handlers[0].output_type == "APIGatewayProxyResponseEvent"

    def test_convenience_function(self):
        """Test the detect_handlers convenience function."""
        java_source = '''
        public class TestHandler implements RequestHandler<String, String> {
            public String handleRequest(String input, Context context) {
                return input;
            }
        }
        '''
        
        handlers = detect_handlers(java_source)
        assert len(handlers) == 1

    def test_no_handlers_in_source(self):
        """Test behavior when no handlers are found."""
        java_source = '''
        public class UtilityClass {
            public static String helper() {
                return "help";
            }
        }
        '''
        
        detector = HandlerDetector()
        handlers = detector.detect(java_source)
        
        assert len(handlers) == 0

    def test_empty_source(self):
        """Test behavior with empty source code."""
        detector = HandlerDetector()
        handlers = detector.detect("")
        
        assert len(handlers) == 0

    def test_whitespace_only_source(self):
        """Test behavior with whitespace-only source code."""
        detector = HandlerDetector()
        handlers = detector.detect("   \n\t  ")
        
        assert len(handlers) == 0

    def test_none_source_raises_error(self):
        """Test that None source raises ValueError."""
        detector = HandlerDetector()
        
        with pytest.raises(ValueError, match="cannot be None"):
            detector.detect(None)

    def test_skips_common_methods(self):
        """Test that common methods like toString are skipped."""
        java_source = '''
        public class MyClass {
            public String toString(Context context) {
                return "string";
            }
            
            public String actualHandler(String input, Context context) {
                return input;
            }
        }
        '''
        
        detector = HandlerDetector()
        handlers = detector.detect(java_source)
        
        # Should only detect actualHandler, not toString
        assert len(handlers) == 1
        assert handlers[0].method_name == "actualHandler"

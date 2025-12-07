"""Tests for the handler detector module."""

import pytest
from lambda_to_gcf_migrator.handler_detector import (
    HandlerDetector,
    HandlerType,
    LambdaHandler
)


class TestHandlerDetector:
    """Test suite for HandlerDetector class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.detector = HandlerDetector()

    def test_detect_request_handler(self):
        """Test detection of RequestHandler implementation."""
        java_code = '''
        package com.example.lambda;
        
        import com.amazonaws.services.lambda.runtime.Context;
        import com.amazonaws.services.lambda.runtime.RequestHandler;
        
        public class MyLambdaHandler implements RequestHandler<APIGatewayProxyRequestEvent, APIGatewayProxyResponseEvent> {
            @Override
            public APIGatewayProxyResponseEvent handleRequest(APIGatewayProxyRequestEvent input, Context context) {
                return new APIGatewayProxyResponseEvent();
            }
        }
        '''
        
        handlers = self.detector.detect_handlers(java_code)
        
        assert len(handlers) == 1
        assert handlers[0].class_name == "MyLambdaHandler"
        assert handlers[0].handler_type == HandlerType.REQUEST_HANDLER
        assert handlers[0].input_type == "APIGatewayProxyRequestEvent"
        assert handlers[0].output_type == "APIGatewayProxyResponseEvent"
        assert handlers[0].package_name == "com.example.lambda"

    def test_detect_stream_handler(self):
        """Test detection of RequestStreamHandler implementation."""
        java_code = '''
        package com.example.stream;
        
        import com.amazonaws.services.lambda.runtime.RequestStreamHandler;
        
        public class StreamProcessor implements RequestStreamHandler {
            @Override
            public void handleRequest(InputStream input, OutputStream output, Context context) {
            }
        }
        '''
        
        handlers = self.detector.detect_handlers(java_code)
        
        assert len(handlers) == 1
        assert handlers[0].class_name == "StreamProcessor"
        assert handlers[0].handler_type == HandlerType.REQUEST_STREAM_HANDLER

    def test_detect_simple_handler(self):
        """Test detection of simple handler method without interface."""
        java_code = '''
        package com.example;
        
        public class SimpleFunction {
            public String handleRequest(Map<String, Object> input, Context context) {
                return "Hello";
            }
        }
        '''
        
        handlers = self.detector.detect_handlers(java_code)
        
        assert len(handlers) == 1
        assert handlers[0].class_name == "SimpleFunction"
        assert handlers[0].handler_type == HandlerType.SIMPLE_HANDLER

    def test_to_gcf_entry_point(self):
        """Test GCF entry point generation."""
        handler = LambdaHandler(
            class_name="MyHandler",
            method_name="handleRequest",
            handler_type=HandlerType.REQUEST_HANDLER,
            package_name="com.example"
        )
        
        assert handler.to_gcf_entry_point() == "com.example.MyHandler"

    def test_to_gcf_entry_point_no_package(self):
        """Test GCF entry point generation without package."""
        handler = LambdaHandler(
            class_name="MyHandler",
            method_name="handleRequest",
            handler_type=HandlerType.REQUEST_HANDLER
        )
        
        assert handler.to_gcf_entry_point() == "MyHandler"

    def test_map_to_gcf_signature(self):
        """Test mapping Lambda handler to GCF signature."""
        handler = LambdaHandler(
            class_name="ApiHandler",
            method_name="handleRequest",
            handler_type=HandlerType.REQUEST_HANDLER,
            input_type="APIGatewayProxyRequestEvent",
            output_type="APIGatewayProxyResponseEvent",
            package_name="com.example"
        )
        
        gcf_config = self.detector.map_to_gcf_signature(handler)
        
        assert gcf_config["entry_point"] == "com.example.ApiHandler"
        assert gcf_config["function_name"] == "api-handler"
        assert gcf_config["runtime"] == "java17"
        assert gcf_config["trigger_type"] == "http"

    def test_infer_trigger_type_s3(self):
        """Test trigger type inference for S3 events."""
        handler = LambdaHandler(
            class_name="S3Processor",
            method_name="handleRequest",
            handler_type=HandlerType.REQUEST_HANDLER,
            input_type="S3Event"
        )
        
        gcf_config = self.detector.map_to_gcf_signature(handler)
        assert gcf_config["trigger_type"] == "google.cloud.storage"

    def test_infer_trigger_type_sns(self):
        """Test trigger type inference for SNS events."""
        handler = LambdaHandler(
            class_name="SnsProcessor",
            method_name="handleRequest",
            handler_type=HandlerType.REQUEST_HANDLER,
            input_type="SNSEvent"
        )
        
        gcf_config = self.detector.map_to_gcf_signature(handler)
        assert gcf_config["trigger_type"] == "google.cloud.pubsub"

    def test_detect_handlers_empty_source_raises_error(self):
        """Test that empty source code raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            self.detector.detect_handlers("")

    def test_detect_handlers_whitespace_only_raises_error(self):
        """Test that whitespace-only source code raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            self.detector.detect_handlers("   \n\t  ")

    def test_detect_handlers_none_raises_error(self):
        """Test that None source code raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            self.detector.detect_handlers(None)

    def test_map_to_gcf_signature_none_handler_raises_error(self):
        """Test that None handler raises ValueError."""
        with pytest.raises(ValueError, match="cannot be None"):
            self.detector.map_to_gcf_signature(None)

    def test_function_name_conversion(self):
        """Test class name to function name conversion."""
        handler = LambdaHandler(
            class_name="MyAwesomeLambdaHandler",
            method_name="handleRequest",
            handler_type=HandlerType.REQUEST_HANDLER
        )
        
        gcf_config = self.detector.map_to_gcf_signature(handler)
        assert gcf_config["function_name"] == "my-awesome-lambda-handler"

    def test_detect_handler_with_generic_types(self):
        """Test detection of handler with complex generic types."""
        java_code = '''
        package com.example;
        
        public class GenericHandler implements RequestHandler<Map<String, Object>, List<String>> {
            public List<String> handleRequest(Map<String, Object> input, Context context) {
                return null;
            }
        }
        '''
        
        handlers = self.detector.detect_handlers(java_code)
        
        assert len(handlers) == 1
        assert handlers[0].input_type == "Map<String, Object>"
        assert handlers[0].output_type == "List<String>"

"""Tests for the Lambda handler detector."""

import pytest
from lambda_to_gcf_migrator.handler_detector import (
    HandlerDetector,
    LambdaHandler,
    GCFEntryPoint,
    HandlerDetectionError
)


class TestHandlerDetector:
    """Test cases for HandlerDetector."""
    
    @pytest.fixture
    def detector(self):
        """Create a fresh detector for each test."""
        return HandlerDetector()
    
    def test_detect_simple_request_handler(self, detector):
        """Test detection of a simple RequestHandler implementation."""
        java_source = '''
        package com.example;
        
        import com.amazonaws.services.lambda.runtime.Context;
        import com.amazonaws.services.lambda.runtime.RequestHandler;
        
        public class MyHandler implements RequestHandler<String, String> {
            public String handleRequest(String input, Context context) {
                return "Hello, " + input;
            }
        }
        '''
        
        handlers = detector.detect_handlers(java_source, "MyHandler.java")
        
        assert len(handlers) == 1
        assert handlers[0].class_name == "MyHandler"
        assert handlers[0].method_name == "handleRequest"
        assert handlers[0].input_type == "String"
        assert handlers[0].output_type == "String"
        assert handlers[0].context_param is True
        assert handlers[0].implements_interface == "RequestHandler"
    
    def test_detect_stream_handler(self, detector):
        """Test detection of RequestStreamHandler."""
        java_source = '''
        public class StreamHandler implements RequestStreamHandler {
            public void handleRequest(InputStream input, OutputStream output, Context context) {
                // Process stream
            }
        }
        '''
        
        handlers = detector.detect_handlers(java_source, "StreamHandler.java")
        
        assert len(handlers) == 1
        assert handlers[0].class_name == "StreamHandler"
        assert handlers[0].input_type == "InputStream"
        assert handlers[0].output_type is None
        assert handlers[0].implements_interface == "RequestStreamHandler"
    
    def test_detect_api_gateway_handler(self, detector):
        """Test detection of API Gateway proxy handler."""
        java_source = '''
        public class ApiHandler implements RequestHandler<APIGatewayProxyRequestEvent, APIGatewayProxyResponseEvent> {
            public APIGatewayProxyResponseEvent handleRequest(APIGatewayProxyRequestEvent request, Context context) {
                return new APIGatewayProxyResponseEvent();
            }
        }
        '''
        
        handlers = detector.detect_handlers(java_source, "ApiHandler.java")
        
        assert len(handlers) == 1
        assert "APIGateway" in handlers[0].input_type
    
    def test_map_to_gcf_http(self, detector):
        """Test mapping Lambda handler to GCF HTTP function."""
        handler = LambdaHandler(
            class_name="ApiHandler",
            method_name="handleRequest",
            input_type="APIGatewayProxyRequestEvent",
            output_type="APIGatewayProxyResponseEvent",
            context_param=True,
            file_path="ApiHandler.java",
            implements_interface="RequestHandler"
        )
        
        gcf = detector.map_to_gcf(handler)
        
        assert gcf.function_type == "http"
        assert gcf.trigger_type == "http"
        assert "HttpRequest" in gcf.method_signature
    
    def test_map_to_gcf_s3_trigger(self, detector):
        """Test mapping S3 triggered Lambda to GCS triggered GCF."""
        handler = LambdaHandler(
            class_name="S3Handler",
            method_name="handleRequest",
            input_type="S3Event",
            output_type="String",
            context_param=True,
            file_path="S3Handler.java",
            implements_interface="RequestHandler"
        )
        
        gcf = detector.map_to_gcf(handler)
        
        assert gcf.function_type == "background"
        assert gcf.trigger_type == "google.storage.object.finalize"
    
    def test_map_to_gcf_sns_trigger(self, detector):
        """Test mapping SNS triggered Lambda to Pub/Sub triggered GCF."""
        handler = LambdaHandler(
            class_name="SnsHandler",
            method_name="handleRequest",
            input_type="SNSEvent",
            output_type=None,
            context_param=True,
            file_path="SnsHandler.java",
            implements_interface="RequestHandler"
        )
        
        gcf = detector.map_to_gcf(handler)
        
        assert gcf.function_type == "background"
        assert gcf.trigger_type == "google.pubsub.topic.publish"
    
    def test_empty_source_raises_error(self, detector):
        """Test that empty source raises HandlerDetectionError."""
        with pytest.raises(HandlerDetectionError) as exc_info:
            detector.detect_handlers("", "empty.java")
        
        assert "Empty or whitespace-only source" in str(exc_info.value)
        assert "empty.java" in str(exc_info.value)
    
    def test_whitespace_only_source_raises_error(self, detector):
        """Test that whitespace-only source raises HandlerDetectionError."""
        with pytest.raises(HandlerDetectionError) as exc_info:
            detector.detect_handlers("   \n\t  ", "whitespace.java")
        
        assert "Empty or whitespace-only source" in str(exc_info.value)
    
    def test_no_class_returns_empty_list(self, detector):
        """Test that source without classes returns empty list."""
        java_source = '''
        package com.example;
        
        // Just some comments
        import java.util.List;
        '''
        
        handlers = detector.detect_handlers(java_source, "noclass.java")
        assert handlers == []
    
    def test_class_without_handler_returns_empty(self, detector):
        """Test that class without handleRequest returns empty list."""
        java_source = '''
        public class NotAHandler {
            public void doSomething() {
                // Not a Lambda handler
            }
        }
        '''
        
        handlers = detector.detect_handlers(java_source, "NotAHandler.java")
        assert handlers == []
    
    def test_generic_type_parameters(self, detector):
        """Test handling of complex generic type parameters."""
        java_source = '''
        public class ComplexHandler implements RequestHandler<Map<String, Object>, List<String>> {
            public List<String> handleRequest(Map<String, Object> input, Context context) {
                return new ArrayList<>();
            }
        }
        '''
        
        handlers = detector.detect_handlers(java_source, "ComplexHandler.java")
        
        assert len(handlers) == 1
        assert "Map<String, Object>" in handlers[0].input_type
    
    def test_get_all_detected_handlers(self, detector):
        """Test accumulation of handlers across multiple calls."""
        source1 = '''
        public class Handler1 implements RequestHandler<String, String> {
            public String handleRequest(String input, Context context) {
                return input;
            }
        }
        '''
        
        source2 = '''
        public class Handler2 implements RequestHandler<Integer, Integer> {
            public Integer handleRequest(Integer input, Context context) {
                return input;
            }
        }
        '''
        
        detector.detect_handlers(source1, "Handler1.java")
        detector.detect_handlers(source2, "Handler2.java")
        
        all_handlers = detector.get_all_detected_handlers()
        assert len(all_handlers) == 2
        assert all_handlers[0].class_name == "Handler1"
        assert all_handlers[1].class_name == "Handler2"
    
    def test_clear_handlers(self, detector):
        """Test clearing detected handlers."""
        source = '''
        public class Handler implements RequestHandler<String, String> {
            public String handleRequest(String input, Context context) {
                return input;
            }
        }
        '''
        
        detector.detect_handlers(source, "Handler.java")
        assert len(detector.get_all_detected_handlers()) == 1
        
        detector.clear()
        assert len(detector.get_all_detected_handlers()) == 0

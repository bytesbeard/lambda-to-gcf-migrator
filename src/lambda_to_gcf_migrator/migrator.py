"""
Core migrator module that orchestrates the Lambda to GCF conversion process.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import javalang
from openai import OpenAI

from .handler_mapper import HandlerMapper, HandlerMapping
from .sdk_analyzer import SDKAnalyzer, SDKAnalysis
from .build_migrator import BuildMigrator, BuildConfig


@dataclass
class ConversionResult:
    """Result of a Lambda to GCF conversion."""
    original_code: str
    gcf_code: str
    handler_mapping: HandlerMapping
    sdk_analysis: SDKAnalysis
    warnings: list[str]


class LambdaMigrator:
    """
    Main class for migrating AWS Lambda Java functions to Google Cloud Functions.
    
    Uses OpenAI for intelligent code analysis and transformation suggestions.
    """
    
    # AWS to GCP service mappings
    SERVICE_MAPPINGS = {
        "s3": "cloud-storage",
        "dynamodb": "firestore",
        "sqs": "pubsub",
        "sns": "pubsub",
        "kinesis": "pubsub",
        "secretsmanager": "secret-manager",
        "ssm": "secret-manager",
    }
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """
        Initialize the migrator with OpenAI credentials.
        
        Args:
            openai_api_key: OpenAI API key. If not provided, reads from OPENAI_API_KEY env var.
        """
        self.api_key = openai_api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenAI API key required. Set OPENAI_API_KEY environment variable "
                "or pass openai_api_key parameter."
            )
        
        self.client = OpenAI(api_key=self.api_key)
        self.handler_mapper = HandlerMapper()
        self.sdk_analyzer = SDKAnalyzer(self.client)
        self.build_migrator = BuildMigrator()
    
    def convert_handler(self, java_file_path: str) -> ConversionResult:
        """
        Convert an AWS Lambda handler to a GCP Cloud Function.
        
        Args:
            java_file_path: Path to the Java Lambda handler file.
            
        Returns:
            ConversionResult containing the converted code and analysis.
        """
        path = Path(java_file_path)
        if not path.exists():
            raise FileNotFoundError(f"Java file not found: {java_file_path}")
        
        original_code = path.read_text()
        warnings = []
        
        # Parse and analyze the Java code
        try:
            tree = javalang.parse.parse(original_code)
        except javalang.parser.JavaSyntaxError as e:
            raise ValueError(f"Failed to parse Java file: {e}")
        
        # Map Lambda handler to GCF entry point
        handler_mapping = self.handler_mapper.map_handler(tree)
        
        # Analyze AWS SDK usage
        sdk_analysis = self.sdk_analyzer.analyze(original_code)
        
        # Generate GCF code using OpenAI
        gcf_code = self._generate_gcf_code(original_code, handler_mapping, sdk_analysis)
        
        # Check for potential issues
        if sdk_analysis.unsupported_services:
            warnings.append(
                f"Unsupported AWS services found: {', '.join(sdk_analysis.unsupported_services)}"
            )
        
        return ConversionResult(
            original_code=original_code,
            gcf_code=gcf_code,
            handler_mapping=handler_mapping,
            sdk_analysis=sdk_analysis,
            warnings=warnings,
        )
    
    def migrate_build_config(self, pom_path: str) -> BuildConfig:
        """
        Convert Maven pom.xml to Gradle build.gradle with GCP dependencies.
        
        Args:
            pom_path: Path to the Maven pom.xml file.
            
        Returns:
            BuildConfig containing the Gradle configuration.
        """
        return self.build_migrator.convert_pom_to_gradle(pom_path)
    
    def _generate_gcf_code(
        self,
        original_code: str,
        handler_mapping: HandlerMapping,
        sdk_analysis: SDKAnalysis,
    ) -> str:
        """
        Use OpenAI to generate GCP Cloud Function code from Lambda code.
        """
        prompt = f"""Convert this AWS Lambda Java handler to a Google Cloud Function.

Original Lambda Handler:
```java
{original_code}
```

Handler Information:
- Original handler method: {handler_mapping.lambda_method}
- Input type: {handler_mapping.input_type}
- Output type: {handler_mapping.output_type}

AWS SDK services used: {', '.join(sdk_analysis.aws_services)}

Please:
1. Convert the Lambda handler signature to GCF HttpFunction or BackgroundFunction
2. Replace AWS SDK calls with GCP equivalents:
   - S3 -> Cloud Storage
   - DynamoDB -> Firestore
   - SQS/SNS -> Pub/Sub
3. Update imports to use GCP client libraries
4. Maintain the same business logic

Return only the converted Java code without explanations."""

        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert Java developer specializing in cloud migrations from AWS to GCP.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        
        return response.choices[0].message.content.strip()

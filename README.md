# Lambda to GCF Migrator

An AI-powered tool that automatically converts AWS Lambda Java functions to Google Cloud Functions with intelligent code transformation using OpenAI.

## Features

- **Handler Signature Mapping**: Automatically detects AWS Lambda handler signatures and converts them to GCP Cloud Functions entry points
- **AI-Powered SDK Analysis**: Uses OpenAI to analyze AWS SDK calls and suggest GCP equivalent services
- **Build Configuration Migration**: Converts Maven `pom.xml` to Gradle `build.gradle` with proper GCP dependencies

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/lambda-to-gcf-migrator.git
cd lambda-to-gcf-migrator

# Install dependencies
pip install -r requirements.txt

# Or install as a package
pip install -e .
```

## Configuration

Set your OpenAI API key as an environment variable:

```bash
export OPENAI_API_KEY="your-api-key-here"
```

## Usage

### Basic Conversion

```bash
# Convert a single Lambda function file
python -m lambda_to_gcf_migrator convert --input path/to/LambdaHandler.java --output output/

# Convert an entire Lambda project
python -m lambda_to_gcf_migrator convert --input path/to/lambda-project/ --output output/

# Include build file migration (pom.xml to build.gradle)
python -m lambda_to_gcf_migrator convert --input path/to/lambda-project/ --output output/ --migrate-build
```

### Analyze AWS SDK Usage

```bash
# Get AI-powered analysis of AWS SDK calls
python -m lambda_to_gcf_migrator analyze --input path/to/LambdaHandler.java
```

### Python API

```python
from lambda_to_gcf_migrator import LambdaMigrator

migrator = LambdaMigrator(openai_api_key="your-key")

# Convert a Lambda handler
result = migrator.convert_handler("path/to/Handler.java")
print(result.gcf_code)

# Migrate build configuration
build_config = migrator.migrate_build_config("path/to/pom.xml")
print(build_config.gradle_content)
```

## Supported AWS Services Mapping

| AWS Service | GCP Equivalent |
|-------------|----------------|
| S3 | Cloud Storage |
| DynamoDB | Firestore/Bigtable |
| SQS | Pub/Sub |
| SNS | Pub/Sub |
| Lambda | Cloud Functions |

## License

MIT License

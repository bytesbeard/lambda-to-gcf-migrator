# Architecture Overview

This document describes the architecture of the Lambda to GCF Migrator tool.

## System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                     Lambda to GCF Migrator                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐      │
│  │   Handler    │    │     SDK      │    │    Build     │      │
│  │   Detector   │───▶│   Analyzer   │───▶│   Migrator   │      │
│  └──────────────┘    └──────────────┘    └──────────────┘      │
│         │                   │                   │               │
│         ▼                   ▼                   ▼               │
│  ┌──────────────────────────────────────────────────────┐      │
│  │                    Migrator Core                      │      │
│  │  - Orchestrates the migration process                 │      │
│  │  - Manages file I/O                                   │      │
│  │  - Generates migration reports                        │      │
│  └──────────────────────────────────────────────────────┘      │
│                            │                                    │
│                            ▼                                    │
│  ┌──────────────────────────────────────────────────────┐      │
│  │                    OpenAI Client                      │      │
│  │  - Analyzes complex SDK usage patterns                │      │
│  │  - Suggests optimal GCP alternatives                  │      │
│  │  - Handles edge cases intelligently                   │      │
│  └──────────────────────────────────────────────────────┘      │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Handler Detector (`handler_detector.py`)

Responsible for parsing Java source files and identifying AWS Lambda handler patterns.

**Key Responsibilities:**
- Parse Java source code using regex patterns
- Identify Lambda handler interfaces (`RequestHandler`, `RequestStreamHandler`)
- Extract handler method signatures
- Map input/output types to GCP equivalents

**Supported Handler Types:**
- `RequestHandler<I, O>` - Standard request/response handler
- `RequestStreamHandler` - Stream-based handler
- POJO handlers with `@LambdaHandler` annotation

### 2. SDK Analyzer (Planned)

Analyzes AWS SDK usage and maps to GCP client libraries.

**Key Responsibilities:**
- Detect AWS SDK imports and usage
- Map AWS services to GCP equivalents
- Generate import statements for GCP libraries
- Transform API calls where possible

### 3. Build Migrator (Planned)

Converts Maven `pom.xml` to Gradle `build.gradle`.

**Key Responsibilities:**
- Parse Maven POM files
- Map AWS dependencies to GCP equivalents
- Generate Gradle build files
- Configure GCP-specific plugins

### 4. Migrator Core (`migrator.py`)

Orchestrates the entire migration process.

**Key Responsibilities:**
- Coordinate component execution
- Manage file system operations
- Generate migration reports
- Handle errors and rollbacks

## Data Flow

1. **Input**: User provides path to Lambda project
2. **Discovery**: Scanner identifies all Java source files
3. **Analysis**: 
   - Handler Detector finds Lambda handlers
   - SDK Analyzer identifies AWS SDK usage
4. **Transformation**:
   - Handlers are converted to GCP format
   - SDK calls are mapped to GCP equivalents
   - Build files are regenerated
5. **Output**: Generated GCP project with migration report

## OpenAI Integration

The tool uses OpenAI for complex transformations that cannot be handled by simple pattern matching:

- **Complex SDK Patterns**: When AWS SDK usage is non-trivial
- **Business Logic Analysis**: Understanding the intent behind code
- **Edge Cases**: Handling unusual or deprecated patterns

### Prompt Engineering

Prompts are structured to provide:
1. Context about the source code
2. Target platform specifications
3. Constraints and requirements
4. Expected output format

## Error Handling

- **Graceful Degradation**: If AI analysis fails, fall back to pattern-based transformation
- **Validation**: Generated code is validated for syntax
- **Rollback**: Failed migrations don't leave partial outputs

## Future Enhancements

1. **Multi-language Support**: Python, Node.js, Go
2. **Terraform Migration**: Infrastructure as Code conversion
3. **Testing Generation**: Automatic test migration
4. **CI/CD Pipeline Migration**: GitHub Actions, Cloud Build

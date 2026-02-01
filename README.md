# Transfer Pricing Documentation Generator

> **AI-Powered Transfer Pricing Documentation Pipeline**

An intelligent document generation system that transforms Excel-based transfer pricing data into professionally formatted DOCX reports using multi-agent AI orchestration.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)
![GraphBit](https://img.shields.io/badge/GraphBit-0.6.1-purple.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Installation](#installation)
- [Usage](#usage)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Configuration](#configuration)
- [Database Schema](#database-schema)

---

## Overview

The Transfer Pricing Documentation Generator automates the creation of transfer pricing compliance documents required for multinational enterprises. It processes Excel workbooks containing entity information, management structures, and intercompany transactions, then uses AI agents to generate professional narrative content.

### Key Capabilities

- **Data Extraction**: Parse complex Excel workbooks with multiple sheets
- **AI Content Generation**: Multi-agent system generates contextual business narratives
- **Statistical Analysis**: Calculate interquartile ranges for benchmarking
- **Document Assembly**: Produce Word documents with proper formatting
- **Web Interface**: User-friendly UI for upload, preview, and download

---

## Architecture

### High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT LAYER                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐         │
│  │   Web Browser   │    │   REST Client   │    │   CLI Tool      │         │
│  │   (index.html)  │    │   (curl/axios)  │    │   (main.py)     │         │
│  └────────┬────────┘    └────────┬────────┘    └────────┬────────┘         │
└───────────┼──────────────────────┼──────────────────────┼───────────────────┘
            │                      │                      │
            ▼                      ▼                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              API LAYER (FastAPI)                             │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ POST        │  │ POST        │  │ POST        │  │ GET         │        │
│  │ /process    │  │ /extract    │  │ /generate-  │  │ /download/  │        │
│  │ (full pipe) │  │ (data only) │  │ content     │  │ {filename}  │        │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └─────────────┘        │
└─────────┼────────────────┼────────────────┼─────────────────────────────────┘
          │                │                │
          ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           ORCHESTRATION LAYER                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    PipelineOrchestrator                               │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────────┐   │  │
│  │  │ Parallel    │  │ Shared      │  │ Workflow Registry           │   │  │
│  │  │ Executor    │  │ Memory      │  │ - entity_workflow           │   │  │
│  │  │             │  │ Context     │  │ - management_workflow       │   │  │
│  │  │             │  │             │  │ - transaction_workflow      │   │  │
│  │  └─────────────┘  └─────────────┘  └─────────────────────────────┘   │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            AGENT LAYER (GraphBit)                            │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐          │
│  │ Entity Workflow  │  │ Management       │  │ Transaction      │          │
│  │                  │  │ Workflow         │  │ Workflow         │          │
│  │ ┌──────────────┐ │  │ ┌──────────────┐ │  │ ┌──────────────┐ │          │
│  │ │ Node.agent() │ │  │ │ Node.agent() │ │  │ │ Node.agent() │ │          │
│  │ │ "Generate    │ │  │ │ "Generate    │ │  │ │ "Generate    │ │          │
│  │ │  entity desc"│ │  │ │  mgmt report"│ │  │ │  tx summary" │ │          │
│  │ └──────┬───────┘ │  │ └──────┬───────┘ │  │ └──────┬───────┘ │          │
│  │        │         │  │        │         │  │        │         │          │
│  │        ▼         │  │        ▼         │  │        ▼         │          │
│  │ ┌──────────────┐ │  │ ┌──────────────┐ │  │ ┌──────────────┐ │          │
│  │ │ @tool        │ │  │ │ @tool        │ │  │ │ @tool        │ │          │
│  │ │ load_entity  │ │  │ │ load_mgmt    │ │  │ │ load_trans   │ │          │
│  │ │ save_content │ │  │ │ save_content │ │  │ │ detect_region│ │          │
│  │ └──────────────┘ │  │ └──────────────┘ │  │ └──────────────┘ │          │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘          │
└─────────────────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              TOOLS LAYER                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ json_loader │  │ quantile_   │  │ region_     │  │ content_    │        │
│  │ .py         │  │ calculator  │  │ detector    │  │ generator   │        │
│  │             │  │ .py         │  │ .py         │  │ .py         │        │
│  │ - load_*    │  │ - calculate │  │ - detect_   │  │ - format_   │        │
│  │ - save_*    │  │   _quantile │  │   region    │  │   content   │        │
│  │ - group_*   │  │   _stats    │  │             │  │             │        │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DATA LAYER                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐             │
│  │ SQLite Database │  │ JSON Files      │  │ DOCX Template   │             │
│  │ (pipeline.db)   │  │ (data/xlsx/)    │  │ (data/template/)│             │
│  │                 │  │                 │  │                 │             │
│  │ - pipeline_runs │  │ - entity.json   │  │ - template-     │             │
│  │ - entity_data   │  │ - management    │  │   final.docx    │             │
│  │ - transactions  │  │   .json         │  │                 │             │
│  │ - generated_    │  │ - transactions  │  │                 │             │
│  │   content       │  │   .json         │  │                 │             │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘             │
└─────────────────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            OUTPUT LAYER                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    final-document.docx                               │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │   │
│  │  │ Cover Page  │  │ Entity      │  │ Transaction │  │ Appendix  │  │   │
│  │  │             │  │ Description │  │ Analysis    │  │ Tables    │  │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Data Flow Pipeline

```
Excel Upload → Data Extraction → JSON Files → AI Processing → Content Generation → DOCX Assembly
     │              │                │              │                │               │
     ▼              ▼                ▼              ▼                ▼               ▼
 .xlsx file    data-pipeline.py   data/xlsx/   GraphBit       output/*.json    final-document.docx
                                              Workflows
```

### Component Interaction Sequence

```
┌────────┐    ┌─────────┐    ┌────────────┐    ┌──────────┐    ┌───────────┐
│ Client │    │   API   │    │Orchestrator│    │ Workflows│    │   Tools   │
└───┬────┘    └────┬────┘    └─────┬──────┘    └────┬─────┘    └─────┬─────┘
    │              │               │                │                │
    │ POST /process│               │                │                │
    │─────────────>│               │                │                │
    │              │ run_pipeline()│                │                │
    │              │──────────────>│                │                │
    │              │               │ execute_parallel()              │
    │              │               │───────────────>│                │
    │              │               │                │ load_data()    │
    │              │               │                │───────────────>│
    │              │               │                │<───────────────│
    │              │               │                │                │
    │              │               │                │ LLM.generate() │
    │              │               │                │────────┐       │
    │              │               │                │<───────┘       │
    │              │               │                │                │
    │              │               │                │ save_content() │
    │              │               │                │───────────────>│
    │              │               │<───────────────│                │
    │              │ docx_path     │                │                │
    │              │<──────────────│                │                │
    │ {docx_file}  │               │                │                │
    │<─────────────│               │                │                │
```

---

## Features

### Core Features

| Feature | Description |
|---------|-------------|
| **Multi-Sheet Excel Parsing** | Extracts data from Description, Management, IC Transactions sheets |
| **AI-Powered Content** | Generates professional narratives using Azure OpenAI GPT-4 |
| **Parallel Processing** | Concurrent workflow execution for faster processing |
| **Statistical Analysis** | Calculates quartiles and IQR for benchmarking |
| **Template-Based Output** | Maintains consistent document formatting |
| **Web Interface** | Drag-and-drop file upload with live preview |
| **Database Tracking** | SQLite persistence for audit trail |

### AI Agent Capabilities

- **Entity Description Agent**: Generates company overview and business description
- **Management Report Agent**: Creates organizational structure narratives
- **Transaction Summary Agent**: Produces transfer pricing transaction analysis

---

## Installation

### Prerequisites

- Python 3.11+
- Azure OpenAI API access (or OpenAI API)

### Setup

```bash
# Clone repository
git clone <repository-url>
cd hackathon

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys
```

### Environment Variables

```env
# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key
AZURE_OPENAI_DEPLOYMENT=gpt-4o-mini
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Or OpenAI Configuration
OPENAI_API_KEY=your-openai-key
```

---

## Usage

### Web Interface

```bash
# Start the server
python api.py

# Open browser
open http://localhost:8000
```

1. Upload Excel file via drag-and-drop
2. Click "Generate Document"
3. Preview the generated content
4. Download the DOCX file

### Command Line

```bash
# Run full pipeline
python main.py

# Run individual components
python data-pipeline.py --input input/data.xlsx
python docx_generator.py
```

### API Usage

```bash
# Full pipeline
curl -X POST http://localhost:8000/process \
  -F "file=@input/data.xlsx"

# Download generated document
curl http://localhost:8000/download/final-document.docx -o output.docx
```

---

## API Reference

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Web interface |
| `GET` | `/api/status` | Health check |
| `POST` | `/process` | Complete pipeline |
| `POST` | `/extract` | Data extraction only |
| `POST` | `/generate-content` | AI content generation |
| `POST` | `/generate-docx` | DOCX generation |
| `GET` | `/download/{filename}` | Download file |
| `GET` | `/files` | List generated files |
| `GET` | `/api/pipeline-runs` | List all runs |
| `GET` | `/api/pipeline-runs/{id}` | Get run details |

### Response Format

```json
{
  "success": true,
  "message": "Pipeline completed successfully",
  "data": {
    "pipeline_run_id": 1,
    "data_pipeline": { ... },
    "agent_pipeline": { ... }
  },
  "files": {
    "docx": "final-document.docx",
    "download_url": "/download/final-document.docx"
  }
}
```

---

## Project Structure

```
hackathon/
├── main.py                    # CLI entry point
├── api.py                     # FastAPI application
├── database.py                # SQLAlchemy ORM models
├── data-pipeline.py           # Excel to JSON extraction
├── docx_generator.py          # DOCX template processing
├── requirements.txt           # Python dependencies
├── .env                       # Environment configuration
│
├── config/                    # Configuration modules
│   ├── __init__.py
│   ├── settings.py            # Pydantic settings
│   └── llm_config.py          # LLM configuration
│
├── core/                      # Core orchestration
│   ├── __init__.py
│   ├── orchestrator.py        # Pipeline orchestrator
│   ├── memory.py              # Shared memory context
│   └── base_pipeline.py       # Base workflow class
│
├── workflows/                 # GraphBit workflows
│   ├── __init__.py
│   ├── entity_workflow.py     # Entity description workflow
│   ├── management_workflow.py # Management report workflow
│   └── transaction_workflow.py# Transaction analysis workflow
│
├── tools/                     # Agent tools
│   ├── __init__.py
│   ├── json_loader.py         # Data loading utilities
│   ├── quantile_calculator.py # Statistical calculations
│   ├── region_detector.py     # Geographic detection
│   └── content_generator.py   # Content formatting
│
├── data/                      # Data directory
│   ├── template/              # DOCX templates
│   │   └── template-final.docx
│   └── xlsx/                  # Extracted JSON files
│
├── input/                     # Upload directory
├── output/                    # Generated files
│   ├── final-document.docx
│   └── *.json
│
└── static/                    # Web interface
    ├── index.html
    ├── app.js
    └── style.css
```

---

## Configuration

### LLM Configuration (`config/llm_config.py`)

```python
from graphbit import LlmConfig

def get_llm_config():
    return LlmConfig(
        provider="azure",
        model="gpt-4o-mini",
        temperature=0.7,
        max_tokens=4000
    )
```

### Orchestrator Configuration

```python
from core.orchestrator import OrchestratorConfig

config = OrchestratorConfig(
    max_concurrent_workflows=3,
    enable_parallel_execution=True,
    fail_fast=False,
    timeout_seconds=300
)
```

---

## Database Schema

### Tables

| Table | Description |
|-------|-------------|
| `pipeline_runs` | Execution tracking and metadata |
| `entity_data` | Company information |
| `management_data` | Personnel records |
| `transaction_data` | IC transaction details |
| `generated_content` | AI-generated text |
| `quantile_stats` | Statistical analysis results |

### Entity Relationship

```
pipeline_runs (1) ──────< (N) entity_data
              (1) ──────< (N) management_data
              (1) ──────< (N) transaction_data
              (1) ──────< (N) generated_content
              (1) ──────< (N) quantile_stats
```

---

## Related Documentation

- [Agent Design Documentation](./docs/AGENT_DESIGN.md)
- [GraphBit Framework Guide](./docs/GRAPHBIT_GUIDE.md)

---

## License

MIT License - see LICENSE file for details.

---

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

## Support

For issues and questions, please open a GitHub issue.

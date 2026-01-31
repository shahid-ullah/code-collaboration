# GraphBit Content Generation Pipeline

A transfer pricing documentation generator built with the **GraphBit AI Agent Framework**.

## Overview

This project uses GraphBit's multi-agent workflows to automatically generate professional transfer pricing documentation from structured JSON data files.

## Features

- **Entity Description Generator**: Creates comprehensive prose from local entity data
- **Management Reporting Generator**: Produces narrative hierarchy descriptions
- **Transaction Summary Generator**: Summarizes IC transactions by type
- **Transaction Type Documentation Generator**: Creates detailed documentation for each transaction type

## Project Structure

```
hackathon/
├── main.py                    # Main pipeline orchestration
├── requirements.txt           # Dependencies
├── agents/                    # GraphBit agent definitions
│   ├── __init__.py
│   ├── entity_agent.py        # Entity description agent
│   ├── management_agent.py    # Management reporting agent
│   ├── transaction_summary_agent.py   # Transaction summary agent
│   └── transaction_content_agent.py   # Transaction content agent
├── utils/                     # Utility functions
│   ├── __init__.py
│   ├── data_loader.py         # JSON data loading
│   └── content_saver.py       # Content saving
├── data/                      # Input data
│   └── xlsx/
│       ├── description-local-entity.json
│       ├── management-reporting.json
│       └── ic-transaction-volumes.json
├── output/                    # Generated output (created on run)
│   ├── description-local-entity-content.json
│   ├── management-reporting-content.json
│   ├── ic-transaction-summary.json
│   └── transaction-types/
│       ├── a1-contract-manufacturing.json
│       └── b1-limited-risk-distribution.json
└── Contract-Manufacturing.json  # Template reference
```

## Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up your LLM API key (choose one):
   ```bash
   # Option 1: OpenAI
   export OPENAI_API_KEY="your-api-key"
   
   # Option 2: Anthropic
   export ANTHROPIC_API_KEY="your-api-key"
   
   # Option 3: DeepSeek
   export DEEPSEEK_API_KEY="your-api-key"
   
   # Option 4: Ollama (no key needed, must have Ollama running locally)
   ```

## Usage

Run the main pipeline:

```bash
python main.py
```

The script will:
1. Load all JSON data files from `data/xlsx/`
2. Generate content using GraphBit agents
3. Save output to `output/` directory

## Output Files

### 1. `description-local-entity-content.json`
Comprehensive prose description of the local entity.

### 2. `management-reporting-content.json`
Natural language narrative of management hierarchy and reporting relationships.

### 3. `ic-transaction-summary.json`
Summaries for each transaction type with aggregated statistics.

### 4. `transaction-types/*.json`
Detailed documentation for each transaction type following the Contract-Manufacturing.json template structure:
- Transaction description
- R&D activities
- Production/Distribution planning
- Logistics
- Assets used
- Risk allocation

## LLM Provider Support

The pipeline automatically selects an LLM provider based on available API keys:

| Priority | Provider | Model | Environment Variable |
|----------|----------|-------|---------------------|
| 1 | OpenAI | gpt-4o-mini | `OPENAI_API_KEY` |
| 2 | Anthropic | claude-sonnet-4-20250514 | `ANTHROPIC_API_KEY` |
| 3 | DeepSeek | deepseek-chat | `DEEPSEEK_API_KEY` |
| 4 | Ollama | llama3.2 | (none - local) |

## GraphBit Framework

This project uses the [GraphBit](https://graphbit.ai) AI agent framework for:
- Creating specialized LLM agents (`Node.agent()`)
- Building multi-agent workflows (`Workflow`)
- Executing with different LLM providers (`LlmConfig`, `Executor`)

## License

MIT

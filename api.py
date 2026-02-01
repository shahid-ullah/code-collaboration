"""
Unified Backend API
====================
FastAPI backend that combines all pipeline components:
1. Data Pipeline - Excel to JSON extraction
2. Agent Pipeline - LLM content generation  
3. DOCX Generator - Document creation

Author: Data Pipeline Team
Date: 2026-02-01
"""

import os
import shutil
import tempfile
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import json

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Depends
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session

# Import pipeline modules
from dotenv import load_dotenv
load_dotenv()

# Import database
from database import init_db, get_db, create_pipeline_run, update_pipeline_run, get_all_pipeline_runs

# Import BitPulse tracer
from core.orchestrator import get_tracer, send_traces

# ============================================================================
# APP CONFIGURATION
# ============================================================================

app = FastAPI(
    title="Transfer Pricing Documentation API",
    description="Unified API for Excel -> JSON -> Content -> DOCX pipeline",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" / "xlsx"
OUTPUT_DIR = BASE_DIR / "output"
TEMPLATE_DIR = BASE_DIR / "data" / "template"
INPUT_DIR = BASE_DIR / "input"

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
INPUT_DIR.mkdir(parents=True, exist_ok=True)

# Initialize database
init_db()

# Mount static files
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


# ============================================================================
# STARTUP EVENT - Initialize BitPulse Tracer
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize BitPulse tracer on startup."""
    try:
        tracer = await get_tracer()
        print("BitPulse tracer initialized")
    except Exception as e:
        print(f"WARNING: BitPulse tracer initialization failed: {e}")


# ============================================================================
# RESPONSE MODELS 
# ============================================================================

class PipelineResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    files: Optional[Dict[str, str]] = None


class StatusResponse(BaseModel):
    status: str
    timestamp: str
    pipelines: Dict[str, bool]


# ============================================================================
# PIPELINE FUNCTIONS
# ============================================================================

def run_data_pipeline(xlsx_path: str, output_dir: str) -> Dict[str, Any]:
    """
    Run the data extraction pipeline.
    
    Args:
        xlsx_path: Path to the Excel file
        output_dir: Directory to save extracted JSON files
        
    Returns:
        Dictionary with paths to generated files
    """
    from pathlib import Path as P
    
    # Import from data-pipeline.py
    import importlib.util
    spec = importlib.util.spec_from_file_location("data_pipeline", BASE_DIR / "data-pipeline.py")
    data_pipeline = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(data_pipeline)
    
    result = data_pipeline.run_complete_pipeline(
        excel_file_path=xlsx_path,
        output_dir=output_dir,
        clean_data=True,
        extract_transactions=True,
        keep_raw_files=False
    )
    
    return {
        "cleaned_files": result.get("cleaned_files", {}),
        "extracted_files": result.get("extracted_files", {})
    }


def run_agent_pipeline(data_dir: str, output_dir: str) -> Dict[str, str]:
    """
    Run the LLM agent content generation pipeline using orchestrated workflows.
    (Synchronous wrapper for async pipeline)
    
    Args:
        data_dir: Directory containing JSON data files
        output_dir: Directory to save generated content
        
    Returns:
        Dictionary with paths to generated content files
    """
    import asyncio
    return asyncio.get_event_loop().run_until_complete(
        run_agent_pipeline_async(data_dir, output_dir)
    )


async def run_agent_pipeline_async(data_dir: str, output_dir: str) -> Dict[str, str]:
    """
    Run the LLM agent content generation pipeline using orchestrated workflows.
    (Async version with BitPulse tracing)
    
    Args:
        data_dir: Directory containing JSON data files
        output_dir: Directory to save generated content
        
    Returns:
        Dictionary with paths to generated content files
    """
    import sys
    from pathlib import Path as P
    
    # Add project to path
    sys.path.insert(0, str(BASE_DIR))
    
    from config.llm_config import get_llm_config
    from core.orchestrator import PipelineOrchestrator, OrchestratorConfig, get_tracer
    from workflows.entity_workflow import EntityWorkflow
    from workflows.management_workflow import ManagementWorkflow
    from workflows.transaction_workflow import TransactionWorkflow
    from tools.json_loader import (
        load_entity_data,
        load_management_data,
        load_transaction_data,
        group_transactions_by_type,
        save_json_file
    )
    
    llm_config = get_llm_config()
    P(output_dir).mkdir(parents=True, exist_ok=True)
    
    generated_files = {}
    
    # Load data
    entity_data = load_entity_data(data_dir)
    management_data = load_management_data(data_dir)
    transaction_data = load_transaction_data(data_dir)
    grouped_transactions = group_transactions_by_type(transaction_data)
    
    # Configure orchestrator with tracer
    orchestrator_config = OrchestratorConfig(
        max_concurrent_workflows=3,
        enable_parallel_execution=True,
        fail_fast=False,
        timeout_seconds=300
    )
    
    # Get tracer (async)
    tracer = await get_tracer()
    orchestrator = PipelineOrchestrator(llm_config, orchestrator_config, tracer=tracer)
    
    # Create and register workflows
    entity_workflow = EntityWorkflow(timeout_seconds=120)
    management_workflow = ManagementWorkflow(timeout_seconds=120)
    transaction_workflow = TransactionWorkflow(timeout_seconds=120)
    
    orchestrator.register_pipeline("entity", entity_workflow)
    orchestrator.register_pipeline("management", management_workflow)
    orchestrator.register_pipeline("transactions", transaction_workflow)
    
    # Set shared context data
    orchestrator.context.set_workflow_context(
        entity_data=entity_data,
        management_data=management_data,
        grouped_transactions=grouped_transactions
    )
    
    # Execute pipelines with async support
    pipeline_order = ["entity", "management", "transactions"]
    result = await orchestrator.execute_sequential_async(pipeline_order)
    
    if result.is_success:
        outputs = result.outputs
        
        # Save entity content
        if "entity_content" in outputs.get("entity", {}):
            entity_file = {
                "content": outputs["entity"]["entity_content"],
                "company_name": outputs["entity"].get("company_name", "Unknown")
            }
            save_json_file(entity_file, str(P(output_dir) / "description-local-entity-content.json"))
            generated_files["entity_content"] = str(P(output_dir) / "description-local-entity-content.json")
        
        # Save management content
        if "management_content" in outputs.get("management", {}):
            mgmt_file = {
                "content": outputs["management"]["management_content"],
                "personnel_count": outputs["management"].get("personnel_count", 0)
            }
            save_json_file(mgmt_file, str(P(output_dir) / "management-reporting-content.json"))
            generated_files["management_content"] = str(P(output_dir) / "management-reporting-content.json")
        
        # Save transaction summaries
        if "transaction_summaries" in outputs.get("transactions", {}):
            save_json_file(
                outputs["transactions"]["transaction_summaries"],
                str(P(output_dir) / "ic-transaction-summary.json")
            )
            generated_files["transaction_summary"] = str(P(output_dir) / "ic-transaction-summary.json")
        
        # Save regions mapping
        if "regions_mapping" in outputs.get("transactions", {}):
            save_json_file(
                outputs["transactions"]["regions_mapping"],
                str(P(output_dir) / "transaction-regions.json")
            )
            generated_files["transaction_regions"] = str(P(output_dir) / "transaction-regions.json")
    
    return generated_files


def run_docx_generator(template_path: str = None, output_path: str = None) -> str:
    """
    Run the DOCX generator.
    
    Args:
        template_path: Path to DOCX template (optional)
        output_path: Path for output DOCX (optional)
        
    Returns:
        Path to generated DOCX file
    """
    import importlib.util
    
    # Import from docx_generator.py
    spec = importlib.util.spec_from_file_location("docx_generator", BASE_DIR / "docx_generator.py")
    docx_gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(docx_gen)
    
    # Run main function
    docx_gen.main()
    
    return str(OUTPUT_DIR / "final-document.docx")


def run_quantile_calculator() -> str:
    """
    Run the quantile calculator using tools module.
    
    Returns:
        Path to generated quantile JSON file
    """
    from tools.json_loader import load_transaction_data, save_json_file
    from tools.quantile_calculator import calculate_transaction_quantiles
    from tools.region_detector import detect_region
    
    # Load transaction data
    transaction_data = load_transaction_data(str(DATA_DIR))
    
    # Calculate quantiles by region
    quantile_results = calculate_transaction_quantiles(transaction_data)
    
    # Save results
    output_path = str(OUTPUT_DIR / "quantile-by-region.json")
    save_json_file(quantile_results, output_path)
    
    return output_path


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the web interface."""
    html_path = BASE_DIR / "static" / "index.html"
    with open(html_path, 'r') as f:
        return f.read()


@app.get("/viewer", response_class=HTMLResponse)
async def document_viewer():
    """Serve the document viewer interface."""
    html_path = BASE_DIR / "static" / "doc-viewer.html"
    with open(html_path, 'r') as f:
        return f.read()


@app.get("/api/status", response_model=StatusResponse)
async def status():
    """API health check and status."""
    return StatusResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        pipelines={
            "data_pipeline": True,
            "agent_pipeline": True,
            "docx_generator": True
        }
    )


@app.post("/process", response_model=PipelineResponse)
async def process_complete_pipeline(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Complete pipeline: Excel -> JSON -> Content -> DOCX
    
    Uploads an Excel file and runs the entire pipeline to generate
    the final transfer pricing document.
    """
    # Create database record
    pipeline_run = create_pipeline_run(db, file.filename)
    
    try:
        # Validate file type
        if not file.filename.endswith(('.xlsx', '.xls', '.xlsm')):
            update_pipeline_run(db, pipeline_run.id, status="failed", error_message="Invalid file type")
            raise HTTPException(status_code=400, detail="File must be an Excel file (.xlsx, .xls, .xlsm)")
        
        # Save uploaded file
        input_path = INPUT_DIR / file.filename
        with open(input_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        print(f"\n{'='*60}")
        print("COMPLETE PIPELINE EXECUTION")
        print(f"{'='*60}")
        print(f"Input: {file.filename}")
        
        # Update status to processing
        update_pipeline_run(db, pipeline_run.id, status="processing")
        
        # Step 1: Data Pipeline
        print("\n[1/4] Running Data Pipeline...")
        data_result = run_data_pipeline(str(input_path), str(DATA_DIR))
        
        # Step 2: Quantile Calculator
        print("\n[2/4] Running Quantile Calculator...")
        quantile_path = run_quantile_calculator()
        
        # Step 3: Agent Pipeline
        print("\n[3/4] Running Agent Pipeline...")
        agent_result = await run_agent_pipeline_async(str(DATA_DIR), str(OUTPUT_DIR))
        
        # Send traces to BitPulse after agent pipeline
        try:
            trace_results = await send_traces()
            print(f"Traces sent: {trace_results['sent']}, Failed: {trace_results['failed']}")
        except Exception as trace_err:
            print(f"WARNING: Failed to send traces: {trace_err}")
        
        # Step 4: DOCX Generator
        print("\n[4/4] Running DOCX Generator...")
        docx_path = run_docx_generator()
        
        print(f"\n{'='*60}")
        print("PIPELINE COMPLETE")
        print(f"{'='*60}")
        
        # Update database with success
        update_pipeline_run(db, pipeline_run.id, status="completed", docx_path=str(Path(docx_path).name))
        
        return PipelineResponse(
            success=True,
            message="Pipeline completed successfully",
            data={
                "data_pipeline": data_result,
                "agent_pipeline": agent_result,
                "quantile_path": quantile_path,
                "pipeline_run_id": pipeline_run.id
            },
            files={
                "docx": str(Path(docx_path).name),
                "download_url": f"/download/{Path(docx_path).name}"
            }
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        
        # Update database with failure
        update_pipeline_run(db, pipeline_run.id, status="failed", error_message=str(e))
        
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/extract", response_model=PipelineResponse)
async def extract_data(file: UploadFile = File(...)):
    """
    Data extraction only: Excel -> JSON
    
    Uploads an Excel file and extracts structured JSON data.
    """
    try:
        if not file.filename.endswith(('.xlsx', '.xls', '.xlsm')):
            raise HTTPException(status_code=400, detail="File must be an Excel file")
        
        # Save uploaded file
        input_path = INPUT_DIR / file.filename
        with open(input_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Run data pipeline
        result = run_data_pipeline(str(input_path), str(DATA_DIR))
        
        return PipelineResponse(
            success=True,
            message="Data extraction completed",
            data=result
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/generate-content", response_model=PipelineResponse)
async def generate_content():
    """
    Agent pipeline only: Generate LLM content from existing JSON files.
    
    Requires JSON files to already exist in data/xlsx directory.
    """
    try:
        # Check if required files exist
        required_files = [
            DATA_DIR / "description-local-entity.json",
            DATA_DIR / "management-reporting.json",
            DATA_DIR / "ic-transaction-volume.json"
        ]
        
        missing = [f for f in required_files if not f.exists()]
        if missing:
            raise HTTPException(
                status_code=400, 
                detail=f"Missing required files: {[str(f.name) for f in missing]}"
            )
        
        # Run agent pipeline
        result = await run_agent_pipeline_async(str(DATA_DIR), str(OUTPUT_DIR))
        
        # Send traces to BitPulse
        try:
            trace_results = await send_traces()
            print(f"Traces sent: {trace_results['sent']}, Failed: {trace_results['failed']}")
        except Exception as trace_err:
            print(f"WARNING: Failed to send traces: {trace_err}")
        
        return PipelineResponse(
            success=True,
            message="Content generation completed",
            data=result
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/generate-docx", response_model=PipelineResponse)
async def generate_docx():
    """
    DOCX generation only: Generate document from existing JSON files.
    
    Requires all JSON files to exist in output directory.
    """
    try:
        # Run DOCX generator
        docx_path = run_docx_generator()
        
        return PipelineResponse(
            success=True,
            message="Document generation completed",
            files={
                "docx": str(Path(docx_path).name),
                "download_url": f"/download/{Path(docx_path).name}"
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/download/{filename}")
async def download_file(filename: str):
    """
    Download a generated file.
    
    Args:
        filename: Name of the file to download
    """
    # Check output directory
    file_path = OUTPUT_DIR / filename
    
    if not file_path.exists():
        # Check data directory
        file_path = DATA_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {filename}")
    
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/octet-stream"
    )


@app.get("/files")
async def list_files():
    """List all generated files in output directory."""
    output_files = list(OUTPUT_DIR.glob("*"))
    data_files = list(DATA_DIR.glob("*.json"))
    
    return {
        "output": [{"name": f.name, "size": f.stat().st_size} for f in output_files if f.is_file()],
        "data": [{"name": f.name, "size": f.stat().st_size} for f in data_files]
    }


class SaveDocumentRequest(BaseModel):
    filename: str
    html_content: str


class ConvertToPDFRequest(BaseModel):
    filename: str
    html_content: str


@app.post("/save-document")
async def save_document(request: SaveDocumentRequest):
    """
    Save edited document content.
    
    Receives HTML content from the editor and updates the document.
    Note: Full HTML-to-DOCX conversion is complex; this saves the HTML alongside the DOCX.
    """
    try:
        # Save the edited HTML content
        html_filename = request.filename.replace('.docx', '-edited.html')
        html_path = OUTPUT_DIR / html_filename
        
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Edited Document</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 2rem; }}
        table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background: #f5f5f5; }}
    </style>
</head>
<body>
{request.html_content}
</body>
</html>""")
        
        return {
            "success": True,
            "message": "Document saved successfully",
            "html_file": html_filename
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/cleanup")
async def cleanup_files():
    """Clean up temporary and generated files."""
    try:
        # Clean input directory
        for f in INPUT_DIR.glob("*"):
            if f.is_file():
                f.unlink()
        
        return {"message": "Cleanup completed", "success": True}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/convert-to-pdf")
async def convert_to_pdf(request: ConvertToPDFRequest):
    """
    Convert HTML content to PDF.
    
    This is a server-side PDF generation option.
    Requires weasyprint to be installed: pip install weasyprint
    """
    try:
        # Try to use weasyprint for server-side PDF generation
        try:
            from weasyprint import HTML, CSS
            
            html_template = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        @page {{
            size: letter;
            margin: 0.75in;
        }}
        body {{
            font-family: 'Times New Roman', Times, serif;
            font-size: 11pt;
            line-height: 1.5;
            color: #000;
        }}
        h1 {{ font-size: 18pt; font-weight: bold; margin: 24px 0 12px 0; }}
        h2 {{ font-size: 14pt; font-weight: bold; margin: 18px 0 10px 0; }}
        h3 {{ font-size: 12pt; font-weight: bold; margin: 14px 0 8px 0; }}
        p {{ margin: 0 0 12px 0; text-align: justify; }}
        table {{ width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 10pt; }}
        th, td {{ border: 1px solid #000; padding: 6px 8px; text-align: left; }}
        th {{ background: #f0f0f0; font-weight: bold; }}
        ul, ol {{ margin: 12px 0; padding-left: 24px; }}
        li {{ margin: 4px 0; }}
    </style>
</head>
<body>
{request.html_content}
</body>
</html>"""
            
            pdf_filename = request.filename.replace('.docx', '').replace('.html', '') + '.pdf'
            pdf_path = OUTPUT_DIR / pdf_filename
            
            HTML(string=html_template).write_pdf(str(pdf_path))
            
            return FileResponse(
                path=str(pdf_path),
                filename=pdf_filename,
                media_type="application/pdf"
            )
            
        except ImportError:
            # Weasyprint not installed - return info for client-side generation
            return {
                "success": False,
                "message": "Server-side PDF generation not available. Use client-side export.",
                "use_client_side": True
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# DATABASE QUERY ENDPOINTS
# ============================================================================

@app.get("/api/pipeline-runs")
async def get_pipeline_runs(limit: int = 50, db: Session = Depends(get_db)):
    """Get all pipeline runs from the database."""
    from database import get_all_pipeline_runs
    
    runs = get_all_pipeline_runs(db, limit=limit)
    return {
        "success": True,
        "count": len(runs),
        "runs": [
            {
                "id": run.id,
                "filename": run.xlsx_filename,
                "status": run.status,
                "created_at": run.created_at.isoformat() if run.created_at else None,
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                "execution_time_ms": run.execution_time_ms,
                "docx_path": run.docx_path,
                "error": run.error_message
            }
            for run in runs
        ]
    }


@app.get("/api/pipeline-runs/{run_id}")
async def get_pipeline_run_detail(run_id: int, db: Session = Depends(get_db)):
    """Get detailed information for a specific pipeline run."""
    from database import export_pipeline_data, get_pipeline_run
    
    run = get_pipeline_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Pipeline run {run_id} not found")
    
    data = export_pipeline_data(db, run_id)
    return {
        "success": True,
        "data": data
    }


@app.get("/api/pipeline-runs/{run_id}/entity")
async def get_entity_data(run_id: int, db: Session = Depends(get_db)):
    """Get entity data for a pipeline run."""
    from database import get_entity_as_dict
    
    data = get_entity_as_dict(db, run_id)
    if not data:
        raise HTTPException(status_code=404, detail=f"Entity data not found for run {run_id}")
    
    return {
        "success": True,
        "entity": data
    }


@app.get("/api/pipeline-runs/{run_id}/management")
async def get_management_data_api(run_id: int, db: Session = Depends(get_db)):
    """Get management data for a pipeline run."""
    from database import get_management_as_list
    
    data = get_management_as_list(db, run_id)
    return {
        "success": True,
        "count": len(data),
        "management": data
    }


@app.get("/api/pipeline-runs/{run_id}/transactions")
async def get_transactions_api(run_id: int, transaction_type: Optional[str] = None, db: Session = Depends(get_db)):
    """Get transaction data for a pipeline run."""
    from database import get_transactions_grouped, get_transactions
    
    if transaction_type:
        transactions = get_transactions(db, run_id, transaction_type)
        data = [t.raw_data for t in transactions if t.raw_data]
    else:
        data = get_transactions_grouped(db, run_id)
    
    return {
        "success": True,
        "transactions": data
    }


@app.get("/api/pipeline-runs/{run_id}/content")
async def get_generated_content_api(run_id: int, content_type: Optional[str] = None, db: Session = Depends(get_db)):
    """Get generated content for a pipeline run."""
    from database import get_entity_content, get_management_content, get_transaction_summaries
    
    if content_type == "entity":
        content = get_entity_content(db, run_id)
        return {"success": True, "content": content}
    elif content_type == "management":
        content = get_management_content(db, run_id)
        return {"success": True, "content": content}
    elif content_type == "transactions":
        content = get_transaction_summaries(db, run_id)
        return {"success": True, "content": content}
    else:
        return {
            "success": True,
            "content": {
                "entity_description": get_entity_content(db, run_id),
                "management_report": get_management_content(db, run_id),
                "transaction_summaries": get_transaction_summaries(db, run_id)
            }
        }


@app.get("/api/pipeline-runs/{run_id}/quantiles")
async def get_quantiles_api(run_id: int, transaction_type: Optional[str] = None, db: Session = Depends(get_db)):
    """Get quantile statistics for a pipeline run."""
    from database import get_quantile_data_as_dict, get_quantile_stats
    
    if transaction_type:
        stats = get_quantile_stats(db, run_id, transaction_type=transaction_type)
        return {
            "success": True,
            "statistics": [
                {
                    "transaction_type": s.transaction_type,
                    "region": s.region,
                    "count": s.count,
                    "minimum": s.minimum,
                    "lower_quartile": s.lower_quartile,
                    "median": s.median,
                    "upper_quartile": s.upper_quartile,
                    "maximum": s.maximum
                }
                for s in stats
            ]
        }
    else:
        data = get_quantile_data_as_dict(db, run_id)
        return {
            "success": True,
            "statistics": data.get("statistics", [])
        }


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "=" * 60)
    print("Transfer Pricing Documentation API")
    print("=" * 60)
    print(f"Base Directory: {BASE_DIR}")
    print(f"Data Directory: {DATA_DIR}")
    print(f"Output Directory: {OUTPUT_DIR}")
    print("=" * 60)
    print("\nEndpoints:")
    print("  POST /process          - Complete pipeline (Excel -> DOCX)")
    print("  POST /extract          - Data extraction (Excel -> JSON)")
    print("  POST /generate-content - Agent pipeline (JSON -> Content)")
    print("  POST /generate-docx    - DOCX generation")
    print("  GET  /download/{file}  - Download generated file")
    print("  GET  /files            - List all files")
    print("=" * 60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)

"""
Database Models and Utilities
==============================
SQLAlchemy models for tracking pipeline runs, input data, and output data.
Provides comprehensive data persistence for the transfer pricing documentation pipeline.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Float, ForeignKey, Boolean, TypeDecorator
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship


# Custom JSON type for SQLite compatibility
class JSONEncodedDict(TypeDecorator):
    """Enables JSON storage by encoding/decoding on the fly."""
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            return json.dumps(value)
        return None

    def process_result_value(self, value, dialect):
        if value is not None:
            return json.loads(value)
        return None


# Database setup
BASE_DIR = Path(__file__).parent
DATABASE_URL = f"sqlite:///{BASE_DIR}/pipeline.db"

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ============================================================================
# MODELS
# ============================================================================

class PipelineRun(Base):
    """Model for tracking pipeline execution runs."""
    
    __tablename__ = "pipeline_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    xlsx_filename = Column(String, nullable=False)
    status = Column(String, default="pending")  # pending, processing, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    docx_path = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)
    execution_time_ms = Column(Float, nullable=True)
    
    # Relationships
    entity_data = relationship("EntityData", back_populates="pipeline_run", uselist=False)
    management_data = relationship("ManagementData", back_populates="pipeline_run")
    transactions = relationship("TransactionData", back_populates="pipeline_run")
    generated_content = relationship("GeneratedContent", back_populates="pipeline_run")
    quantile_stats = relationship("QuantileStats", back_populates="pipeline_run")
    
    def __repr__(self):
        return f"<PipelineRun(id={self.id}, file={self.xlsx_filename}, status={self.status})>"


class EntityData(Base):
    """Model for storing entity/company information."""
    
    __tablename__ = "entity_data"
    
    id = Column(Integer, primary_key=True, index=True)
    pipeline_run_id = Column(Integer, ForeignKey("pipeline_runs.id"), nullable=False)
    company_name = Column(String, nullable=False)
    address = Column(Text, nullable=True)
    tax_id = Column(String, nullable=True)
    management = Column(Text, nullable=True)
    year_of_incorporation = Column(String, nullable=True)
    principal_activity = Column(Text, nullable=True)
    local_business_strategy = Column(Text, nullable=True)
    local_key_products = Column(Text, nullable=True)
    total_employees = Column(Integer, nullable=True)
    employees_distribution = Column(JSONEncodedDict, nullable=True)  # JSON for flexible storage
    local_customers = Column(Text, nullable=True)
    local_suppliers = Column(Text, nullable=True)
    local_competitors = Column(Text, nullable=True)
    significant_changes = Column(Text, nullable=True)
    financial_year = Column(String, nullable=True)
    raw_data = Column(JSONEncodedDict, nullable=True)  # Store full original JSON
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    pipeline_run = relationship("PipelineRun", back_populates="entity_data")
    
    def __repr__(self):
        return f"<EntityData(id={self.id}, company={self.company_name})>"


class ManagementData(Base):
    """Model for storing management personnel information."""
    
    __tablename__ = "management_data"
    
    id = Column(Integer, primary_key=True, index=True)
    pipeline_run_id = Column(Integer, ForeignKey("pipeline_runs.id"), nullable=False)
    person_name = Column(String, nullable=False)
    function_role = Column(String, nullable=True)
    reports_to = Column(String, nullable=True)
    location = Column(String, nullable=True)
    start_date = Column(String, nullable=True)
    end_date = Column(String, nullable=True)
    is_current = Column(Boolean, default=True)
    raw_data = Column(JSONEncodedDict, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    pipeline_run = relationship("PipelineRun", back_populates="management_data")
    
    def __repr__(self):
        return f"<ManagementData(id={self.id}, name={self.person_name}, role={self.function_role})>"


class TransactionData(Base):
    """Model for storing intercompany transaction data."""
    
    __tablename__ = "transaction_data"
    
    id = Column(Integer, primary_key=True, index=True)
    pipeline_run_id = Column(Integer, ForeignKey("pipeline_runs.id"), nullable=False)
    transaction_type = Column(String, nullable=False)  # e.g., A1, B1, E1
    transaction_description = Column(Text, nullable=True)
    ic_provider = Column(String, nullable=True)
    ic_recipient = Column(String, nullable=True)
    provider_country = Column(String, nullable=True)
    recipient_country = Column(String, nullable=True)
    region = Column(String, nullable=True)
    amount_eur = Column(Float, nullable=True)
    amount_usd = Column(Float, nullable=True)
    currency = Column(String, default="EUR")
    flow_direction = Column(String, nullable=True)  # income/expense
    contract_name = Column(String, nullable=True)
    year_of_contract = Column(String, nullable=True)
    raw_data = Column(JSONEncodedDict, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    pipeline_run = relationship("PipelineRun", back_populates="transactions")
    
    def __repr__(self):
        return f"<TransactionData(id={self.id}, type={self.transaction_type}, amount={self.amount_eur})>"


class GeneratedContent(Base):
    """Model for storing AI-generated content."""
    
    __tablename__ = "generated_content"
    
    id = Column(Integer, primary_key=True, index=True)
    pipeline_run_id = Column(Integer, ForeignKey("pipeline_runs.id"), nullable=False)
    content_type = Column(String, nullable=False)  # entity_description, management_report, transaction_summary
    transaction_type = Column(String, nullable=True)  # For transaction summaries
    content = Column(Text, nullable=False)
    model_used = Column(String, nullable=True)
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    generation_time_ms = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    pipeline_run = relationship("PipelineRun", back_populates="generated_content")
    
    def __repr__(self):
        return f"<GeneratedContent(id={self.id}, type={self.content_type})>"


class QuantileStats(Base):
    """Model for storing quantile/IQR statistics."""
    
    __tablename__ = "quantile_stats"
    
    id = Column(Integer, primary_key=True, index=True)
    pipeline_run_id = Column(Integer, ForeignKey("pipeline_runs.id"), nullable=False)
    transaction_type = Column(String, nullable=False)
    region = Column(String, nullable=True)
    count = Column(Integer, nullable=True)
    minimum = Column(Float, nullable=True)
    lower_quartile = Column(Float, nullable=True)
    median = Column(Float, nullable=True)
    upper_quartile = Column(Float, nullable=True)
    maximum = Column(Float, nullable=True)
    minimum_usd = Column(Float, nullable=True)
    lower_quartile_usd = Column(Float, nullable=True)
    median_usd = Column(Float, nullable=True)
    upper_quartile_usd = Column(Float, nullable=True)
    maximum_usd = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    pipeline_run = relationship("PipelineRun", back_populates="quantile_stats")
    
    def __repr__(self):
        return f"<QuantileStats(id={self.id}, type={self.transaction_type}, region={self.region})>"


# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================

def init_db():
    """Initialize the database, creating all tables."""
    Base.metadata.create_all(bind=engine)
    print("✓ Database initialized")


def get_db() -> Session:
    """Get a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_session() -> Session:
    """Get a database session (non-generator version)."""
    return SessionLocal()


# ============================================================================
# PIPELINE RUN OPERATIONS
# ============================================================================

def create_pipeline_run(db: Session, xlsx_filename: str) -> PipelineRun:
    """Create a new pipeline run record."""
    run = PipelineRun(xlsx_filename=xlsx_filename, status="pending")
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def update_pipeline_run(
    db: Session,
    run_id: int,
    status: Optional[str] = None,
    docx_path: Optional[str] = None,
    error_message: Optional[str] = None,
    execution_time_ms: Optional[float] = None
) -> Optional[PipelineRun]:
    """Update a pipeline run record."""
    run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
    if not run:
        return None
    
    if status:
        run.status = status
    if docx_path:
        run.docx_path = docx_path
    if error_message:
        run.error_message = error_message
    if execution_time_ms:
        run.execution_time_ms = execution_time_ms
    
    if status == "completed":
        run.completed_at = datetime.utcnow()
    
    db.commit()
    db.refresh(run)
    return run


def get_pipeline_run(db: Session, run_id: int) -> Optional[PipelineRun]:
    """Get a pipeline run by ID."""
    return db.query(PipelineRun).filter(PipelineRun.id == run_id).first()


def get_all_pipeline_runs(db: Session, limit: int = 100) -> list[PipelineRun]:
    """Get all pipeline runs, ordered by most recent first."""
    return db.query(PipelineRun).order_by(PipelineRun.created_at.desc()).limit(limit).all()


# ============================================================================
# ENTITY DATA OPERATIONS
# ============================================================================

def save_entity_data(db: Session, pipeline_run_id: int, entity_dict: Dict[str, Any]) -> EntityData:
    """Save entity data from parsed JSON to database."""
    
    # Extract employee distribution
    employees_dist = {
        "sales": entity_dict.get("number of employees carrying out a distribution (sales) related function"),
        "manufacturing": entity_dict.get("number of employees carrying out a manufacturing function"),
        "rd": entity_dict.get("number of employees carrying out R&D"),
        "administrative": entity_dict.get("number of employees carrying out administrative tasks")
    }
    
    entity = EntityData(
        pipeline_run_id=pipeline_run_id,
        company_name=entity_dict.get("Company name", "Unknown"),
        address=entity_dict.get("Address of company"),
        tax_id=entity_dict.get("Tax identification number"),
        management=entity_dict.get("Management"),
        year_of_incorporation=entity_dict.get("Year of incorporation"),
        principal_activity=entity_dict.get("Principal activity"),
        local_business_strategy=entity_dict.get("Local business strategy"),
        local_key_products=entity_dict.get("Local key products/services"),
        total_employees=entity_dict.get("Number of employees"),
        employees_distribution=employees_dist,
        local_customers=entity_dict.get("Local customers (examples)"),
        local_suppliers=entity_dict.get("Local suppliers (examples)"),
        local_competitors=entity_dict.get("Local competitors (examples)"),
        significant_changes=entity_dict.get("Significant changes in the activities and functions performed by the local entity (such as shifts of production functions to other entities, closures, divestures, intangible transfers, restructurings, etc.)"),
        financial_year=_extract_financial_year(entity_dict.get("comment_on_this_table", "")),
        raw_data=entity_dict
    )
    
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity


def get_entity_data(db: Session, pipeline_run_id: int) -> Optional[EntityData]:
    """Get entity data for a pipeline run."""
    return db.query(EntityData).filter(EntityData.pipeline_run_id == pipeline_run_id).first()


def get_entity_as_dict(db: Session, pipeline_run_id: int) -> Dict[str, Any]:
    """Get entity data as dictionary (for template replacement)."""
    entity = get_entity_data(db, pipeline_run_id)
    if not entity:
        return {}
    return entity.raw_data or {}


# ============================================================================
# MANAGEMENT DATA OPERATIONS
# ============================================================================

def save_management_data(db: Session, pipeline_run_id: int, management_list: List[Dict[str, Any]]) -> List[ManagementData]:
    """Save management personnel data from parsed JSON to database."""
    saved = []
    
    for person in management_list:
        mgmt = ManagementData(
            pipeline_run_id=pipeline_run_id,
            person_name=person.get("Name", person.get("name", "Unknown")),
            function_role=person.get("Function", person.get("function")),
            reports_to=person.get("Reports to", person.get("reports_to")),
            location=person.get("Location", person.get("location")),
            start_date=person.get("Start Date", person.get("start_date")),
            end_date=person.get("End Date", person.get("end_date")),
            is_current=not bool(person.get("End Date", person.get("end_date"))),
            raw_data=person
        )
        db.add(mgmt)
        saved.append(mgmt)
    
    db.commit()
    for m in saved:
        db.refresh(m)
    return saved


def get_management_data(db: Session, pipeline_run_id: int) -> List[ManagementData]:
    """Get all management data for a pipeline run."""
    return db.query(ManagementData).filter(ManagementData.pipeline_run_id == pipeline_run_id).all()


def get_management_as_list(db: Session, pipeline_run_id: int) -> List[Dict[str, Any]]:
    """Get management data as list of dictionaries."""
    records = get_management_data(db, pipeline_run_id)
    return [r.raw_data for r in records if r.raw_data]


# ============================================================================
# TRANSACTION DATA OPERATIONS
# ============================================================================

def save_transaction_data(db: Session, pipeline_run_id: int, transactions: List[Dict[str, Any]]) -> List[TransactionData]:
    """Save transaction data from parsed JSON to database."""
    saved = []
    
    for trans in transactions:
        # Handle nested Contract object
        contract_data = trans.get("Contract", {})
        if isinstance(contract_data, dict):
            contract_name = contract_data.get("Name of Contract", contract_data.get("Contract", ""))
            year_of_contract = str(contract_data.get("Year of Contract", ""))
        else:
            contract_name = str(contract_data) if contract_data else ""
            year_of_contract = str(trans.get("Year of Contract", ""))
        
        # Handle amount values - could be strings or numbers
        amount_eur = trans.get("Transaction volume\n[EUR]", trans.get("EUR", trans.get("amount_eur")))
        if isinstance(amount_eur, str):
            try:
                amount_eur = float(amount_eur.replace(",", ""))
            except:
                amount_eur = None
        
        txn = TransactionData(
            pipeline_run_id=pipeline_run_id,
            transaction_type=trans.get("Transaction type", trans.get("Transaction Type", trans.get("transaction_type", ""))),
            transaction_description=trans.get("Transaction description", trans.get("Transaction Description")),
            ic_provider=trans.get("IC Provider", trans.get("ic_provider")),
            ic_recipient=trans.get("IC Recipient", trans.get("ic_recipient")),
            provider_country=trans.get("Provider country", trans.get("Provider Country", trans.get("provider_country"))),
            recipient_country=trans.get("Receiver country", trans.get("Recipient Country", trans.get("recipient_country"))),
            region=trans.get("Region", trans.get("region")),
            amount_eur=amount_eur,
            amount_usd=trans.get("USD", trans.get("amount_usd")),
            currency=trans.get("Currency", "EUR"),
            flow_direction=trans.get("Flow Direction", trans.get("flow_direction")),
            contract_name=contract_name,
            year_of_contract=year_of_contract,
            raw_data=trans  # This will be JSON-encoded by JSONEncodedDict
        )
        db.add(txn)
        saved.append(txn)
    
    db.commit()
    for t in saved:
        db.refresh(t)
    return saved


def get_transactions(db: Session, pipeline_run_id: int, transaction_type: Optional[str] = None) -> List[TransactionData]:
    """Get transactions for a pipeline run, optionally filtered by type."""
    query = db.query(TransactionData).filter(TransactionData.pipeline_run_id == pipeline_run_id)
    if transaction_type:
        query = query.filter(TransactionData.transaction_type == transaction_type)
    return query.all()


def get_transactions_grouped(db: Session, pipeline_run_id: int) -> Dict[str, List[Dict[str, Any]]]:
    """Get transactions grouped by transaction type."""
    transactions = get_transactions(db, pipeline_run_id)
    grouped = {}
    for t in transactions:
        if t.transaction_type not in grouped:
            grouped[t.transaction_type] = []
        grouped[t.transaction_type].append(t.raw_data or {})
    return grouped


def get_unique_transaction_types(db: Session, pipeline_run_id: int) -> List[Dict[str, str]]:
    """Get unique transaction types for a pipeline run."""
    transactions = get_transactions(db, pipeline_run_id)
    seen = {}
    for t in transactions:
        if t.transaction_type and t.transaction_type not in seen:
            seen[t.transaction_type] = {
                "type": t.transaction_type,
                "description": t.transaction_description or ""
            }
    return list(seen.values())


# ============================================================================
# GENERATED CONTENT OPERATIONS
# ============================================================================

def save_generated_content(
    db: Session,
    pipeline_run_id: int,
    content_type: str,
    content: str,
    transaction_type: Optional[str] = None,
    model_used: Optional[str] = None,
    generation_time_ms: Optional[float] = None
) -> GeneratedContent:
    """Save AI-generated content to database."""
    
    # Check if content already exists for this type (update if so)
    existing = db.query(GeneratedContent).filter(
        GeneratedContent.pipeline_run_id == pipeline_run_id,
        GeneratedContent.content_type == content_type,
        GeneratedContent.transaction_type == transaction_type
    ).first()
    
    if existing:
        existing.content = content
        existing.model_used = model_used
        existing.generation_time_ms = generation_time_ms
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing
    
    gen_content = GeneratedContent(
        pipeline_run_id=pipeline_run_id,
        content_type=content_type,
        transaction_type=transaction_type,
        content=content,
        model_used=model_used,
        generation_time_ms=generation_time_ms
    )
    
    db.add(gen_content)
    db.commit()
    db.refresh(gen_content)
    return gen_content


def get_generated_content(
    db: Session,
    pipeline_run_id: int,
    content_type: Optional[str] = None,
    transaction_type: Optional[str] = None
) -> List[GeneratedContent]:
    """Get generated content for a pipeline run."""
    query = db.query(GeneratedContent).filter(GeneratedContent.pipeline_run_id == pipeline_run_id)
    if content_type:
        query = query.filter(GeneratedContent.content_type == content_type)
    if transaction_type:
        query = query.filter(GeneratedContent.transaction_type == transaction_type)
    return query.all()


def get_entity_content(db: Session, pipeline_run_id: int) -> Optional[str]:
    """Get entity description content."""
    content = db.query(GeneratedContent).filter(
        GeneratedContent.pipeline_run_id == pipeline_run_id,
        GeneratedContent.content_type == "entity_description"
    ).first()
    return content.content if content else None


def get_management_content(db: Session, pipeline_run_id: int) -> Optional[str]:
    """Get management report content."""
    content = db.query(GeneratedContent).filter(
        GeneratedContent.pipeline_run_id == pipeline_run_id,
        GeneratedContent.content_type == "management_report"
    ).first()
    return content.content if content else None


def get_transaction_summaries(db: Session, pipeline_run_id: int) -> Dict[str, str]:
    """Get all transaction summaries as dictionary."""
    contents = db.query(GeneratedContent).filter(
        GeneratedContent.pipeline_run_id == pipeline_run_id,
        GeneratedContent.content_type == "transaction_summary"
    ).all()
    return {c.transaction_type: c.content for c in contents if c.transaction_type}


# ============================================================================
# QUANTILE STATS OPERATIONS
# ============================================================================

def save_quantile_stats(
    db: Session,
    pipeline_run_id: int,
    stats_list: List[Dict[str, Any]]
) -> List[QuantileStats]:
    """Save quantile statistics to database."""
    saved = []
    
    for stat in stats_list:
        qs = QuantileStats(
            pipeline_run_id=pipeline_run_id,
            transaction_type=stat.get("Transaction_Type", ""),
            region=stat.get("Region"),
            count=stat.get("Count"),
            minimum=stat.get("Minimum"),
            lower_quartile=stat.get("Lower_Quartile"),
            median=stat.get("Median"),
            upper_quartile=stat.get("Upper_Quartile"),
            maximum=stat.get("Maximum"),
            minimum_usd=stat.get("Minimum_USD"),
            lower_quartile_usd=stat.get("Lower_Quartile_USD"),
            median_usd=stat.get("Median_USD"),
            upper_quartile_usd=stat.get("Upper_Quartile_USD"),
            maximum_usd=stat.get("Maximum_USD")
        )
        db.add(qs)
        saved.append(qs)
    
    db.commit()
    for q in saved:
        db.refresh(q)
    return saved


def get_quantile_stats(
    db: Session,
    pipeline_run_id: int,
    transaction_type: Optional[str] = None,
    region: Optional[str] = None
) -> List[QuantileStats]:
    """Get quantile statistics for a pipeline run."""
    query = db.query(QuantileStats).filter(QuantileStats.pipeline_run_id == pipeline_run_id)
    if transaction_type:
        query = query.filter(QuantileStats.transaction_type == transaction_type)
    if region:
        query = query.filter(QuantileStats.region == region)
    return query.all()


def get_quantile_data_as_dict(db: Session, pipeline_run_id: int) -> Dict[str, Any]:
    """Get quantile data in the format expected by docx_generator."""
    stats = get_quantile_stats(db, pipeline_run_id)
    statistics = []
    for s in stats:
        statistics.append({
            "Transaction_Type": s.transaction_type,
            "Region": s.region,
            "Count": s.count,
            "Minimum": s.minimum,
            "Lower_Quartile": s.lower_quartile,
            "Median": s.median,
            "Upper_Quartile": s.upper_quartile,
            "Maximum": s.maximum,
            "Minimum_USD": s.minimum_usd,
            "Lower_Quartile_USD": s.lower_quartile_usd,
            "Median_USD": s.median_usd,
            "Upper_Quartile_USD": s.upper_quartile_usd,
            "Maximum_USD": s.maximum_usd
        })
    return {"statistics": statistics}


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _extract_financial_year(comment: str) -> str:
    """Extract financial year from comment like 'FY 2023' -> '2023'."""
    import re
    match = re.search(r'FY\s*(\d{4})', comment or "")
    return match.group(1) if match else ""


def load_all_data_to_db(
    db: Session,
    pipeline_run_id: int,
    entity_data: Dict[str, Any],
    management_data: List[Dict[str, Any]],
    transactions: List[Dict[str, Any]],
    quantile_stats: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Load all input data into database for a pipeline run.
    
    Args:
        db: Database session
        pipeline_run_id: ID of the pipeline run
        entity_data: Entity/company data dictionary
        management_data: List of management personnel dictionaries
        transactions: List of transaction dictionaries
        quantile_stats: Optional list of quantile statistics
        
    Returns:
        Dictionary with counts of saved records
    """
    result = {}
    
    # Save entity data
    entity = save_entity_data(db, pipeline_run_id, entity_data)
    result["entity"] = 1 if entity else 0
    
    # Save management data
    mgmt = save_management_data(db, pipeline_run_id, management_data)
    result["management"] = len(mgmt)
    
    # Save transaction data
    txns = save_transaction_data(db, pipeline_run_id, transactions)
    result["transactions"] = len(txns)
    
    # Save quantile stats if provided
    if quantile_stats:
        stats = save_quantile_stats(db, pipeline_run_id, quantile_stats)
        result["quantile_stats"] = len(stats)
    
    return result


def export_pipeline_data(db: Session, pipeline_run_id: int) -> Dict[str, Any]:
    """
    Export all data for a pipeline run as a dictionary.
    Useful for creating JSON exports or debugging.
    """
    run = get_pipeline_run(db, pipeline_run_id)
    if not run:
        return {}
    
    return {
        "pipeline_run": {
            "id": run.id,
            "xlsx_filename": run.xlsx_filename,
            "status": run.status,
            "created_at": run.created_at.isoformat() if run.created_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "execution_time_ms": run.execution_time_ms
        },
        "entity_data": get_entity_as_dict(db, pipeline_run_id),
        "management_data": get_management_as_list(db, pipeline_run_id),
        "transactions": get_transactions_grouped(db, pipeline_run_id),
        "generated_content": {
            "entity_description": get_entity_content(db, pipeline_run_id),
            "management_report": get_management_content(db, pipeline_run_id),
            "transaction_summaries": get_transaction_summaries(db, pipeline_run_id)
        },
        "quantile_stats": get_quantile_data_as_dict(db, pipeline_run_id)
    }


if __name__ == "__main__":
    # Initialize database when run directly
    init_db()
    print(f"Database created at: {DATABASE_URL}")

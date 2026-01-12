# Data Loading Extension Guide

## Overview

This guide is for extending the DB Migration Pipeline to include the **Data Loading** stage. The schema extraction pipeline produces DDL statements that you will use to create tables and build an ETL pipeline.

## Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                   PHASE 1: SCHEMA MIGRATION (EXISTING)           │
├─────────────────────────────────────────────────────────────────┤
│  Input                                                            │
│    ↓                                                              │
│  1. Extract Schema (source DB) → Raw Database Structure          │
│    ↓                                                              │
│  2. Canonical Conversion → Database-agnostic Form                │
│    ↓                                                              │
│  3. Type Mapping → Target DB Types                               │
│    ↓                                                              │
│  4. Dependency Analysis → Table Execution Order                  │
│    ↓                                                              │
│  5. FK Deferral → Handle Circular Dependencies                   │
│    ↓                                                              │
│  6. DDL Generation → CREATE TABLE & ALTER TABLE Statements       │
│    ↓                                                              │
│  Output: PipelineOutput (DDL + Metadata)                         │
└─────────────────────────────────────────────────────────────────┘
        ↓
┌─────────────────────────────────────────────────────────────────┐
│              PHASE 2: DATA LOADING (YOUR EXTENSION)              │
├─────────────────────────────────────────────────────────────────┤
│  Input: PipelineOutput (JSON file or Python object)              │
│    ↓                                                              │
│  1. Parse DDL Statements                                         │
│    ↓                                                              │
│  2. Create Tables in Target Database                             │
│    ↓                                                              │
│  3. Extract Data from Source DB                                  │
│    ↓                                                              │
│  4. Transform & Validate Data                                    │
│    ↓                                                              │
│  5. Load Data to Target Tables (in execution order)              │
│    ↓                                                              │
│  Output: DataLoadingOutput (execution results, row counts, etc.) │
└─────────────────────────────────────────────────────────────────┘
```

## Input/Output Contracts

### Phase 1 Output (Your Input)

The schema migration phase produces a `PipelineOutput` object with:

```python
@dataclass
class PipelineOutput:
    # DDL Statements to create tables in target database
    ddl_statements: List[DDLStatement]
    
    # Database type information
    source_db_type: str          # 'postgres', 'mysql', 'mssql', 'oracle'
    target_db_type: str          # 'postgres', 'mysql', 'mssql', 'oracle'
    
    # Counts
    schema_count: int
    table_count: int
    
    # Schema structure metadata
    schema_metadata: Dict[str, Any]  # Full schema structure with columns, types, PKs, FKs
    
    # Execution guidance
    execution_order: List[str]   # Table names in dependency order
    circular_dependencies: List[str]  # Tables with circular FK dependencies
    
    # Errors and warnings
    errors: List[str]
    warnings: List[str]
```

### DDL Statement Structure

Each `DDLStatement` contains:

```python
@dataclass
class DDLStatement:
    statement_type: str         # 'CREATE_TABLE' or 'ALTER_TABLE_FK'
    database: str              # Database name
    schema: str                # Schema name
    table: str                 # Table name
    statement: str             # The actual SQL statement
    execution_order: int       # Order index
    dependencies: List[str]    # List of table names this depends on
```

### Usage Example

```python
from src.pipeline.migration_pipeline import MigrationPipeline, PipelineInput, DatabaseType

# Initialize pipeline
pipeline = MigrationPipeline(rules_path="./canonical_form/rules")

# Configure migration
input_config = PipelineInput(
    source_connection_url="postgresql://user:pass@localhost/source_db",
    source_db_type=DatabaseType.POSTGRES,
    target_db_type=DatabaseType.MYSQL
)

# Execute phase 1: Schema Migration
output = pipeline.execute(input_config)

# Save output for phase 2
output.to_json("migration_output.json")
```

## Building Your Data Loading Extension

### 1. Create a New Module

Create `src/pipeline/data_loading_pipeline.py`:

```python
from dataclasses import dataclass, field
from typing import List, Dict, Any
from src.pipeline.migration_pipeline import PipelineOutput

@dataclass
class DataLoadingMetrics:
    """Metrics for each table loaded"""
    schema: str
    table: str
    rows_extracted: int
    rows_loaded: int
    rows_failed: int
    execution_time_seconds: float
    status: str  # 'SUCCESS', 'FAILED', 'PARTIAL'

@dataclass
class DataLoadingOutput:
    """Your output contract - extends the schema migration output"""
    # Reference to phase 1 output
    migration_output: PipelineOutput
    
    # Data loading results
    metrics: List[DataLoadingMetrics] = field(default_factory=list)
    total_rows_loaded: int = 0
    total_rows_failed: int = 0
    execution_time_seconds: float = 0.0
    
    # Status tracking
    tables_created: List[str] = field(default_factory=list)
    tables_failed: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

class DataLoadingPipeline:
    """Execute data loading phase"""
    
    def __init__(self, migration_output: PipelineOutput):
        """
        Initialize with phase 1 output
        
        Args:
            migration_output: PipelineOutput from schema migration
        """
        self.output = migration_output
        self.loading_output = DataLoadingOutput(migration_output=migration_output)
    
    def execute(self, 
                source_connection_url: str,
                target_connection_url: str) -> DataLoadingOutput:
        """
        Execute data loading pipeline
        
        Args:
            source_connection_url: Source database connection
            target_connection_url: Target database connection
            
        Returns:
            DataLoadingOutput with loading metrics
        """
        # Step 1: Create tables from DDL statements
        self._step_create_tables(target_connection_url)
        
        # Step 2: Extract and load data (respect execution_order for FKs)
        self._step_extract_and_load(source_connection_url, target_connection_url)
        
        # Step 3: Apply deferred foreign keys
        self._step_apply_deferred_fks(target_connection_url)
        
        return self.loading_output
    
    def _step_create_tables(self, target_connection_url: str) -> None:
        """Execute CREATE TABLE statements"""
        # Implementation here
        pass
    
    def _step_extract_and_load(self, 
                              source_connection_url: str,
                              target_connection_url: str) -> None:
        """Extract from source, transform, load to target"""
        # Use self.output.execution_order to load tables in dependency order
        # This handles circular FK dependencies properly
        for table_name in self.output.execution_order:
            # Extract from source
            # Transform if needed
            # Load to target
            pass
    
    def _step_apply_deferred_fks(self, target_connection_url: str) -> None:
        """Apply ALTER TABLE statements for deferred FKs"""
        # Execute ALTER TABLE statements from PipelineOutput.ddl_statements
        # where statement_type == 'ALTER_TABLE_FK'
        pass
```

### 2. Key Integration Points

**Access execution order:**
```python
for table_name in pipeline_output.execution_order:
    # Load tables in this order to avoid FK constraint violations
```

**Access table structure:**
```python
for schema_name, schema_info in pipeline_output.schema_metadata.items():
    for table_info in schema_info['tables']:
        table_name = table_info['name']
        columns = table_info['columns']  # List of column dicts
        primary_key = table_info['primary_key']
        foreign_keys = table_info['foreign_keys']
```

**Get all DDL statements:**
```python
create_table_statements = [
    stmt for stmt in pipeline_output.ddl_statements
    if stmt.statement_type == 'CREATE_TABLE'
]

deferred_fk_statements = [
    stmt for stmt in pipeline_output.ddl_statements
    if stmt.statement_type == 'ALTER_TABLE_FK'
]
```

**Handle circular dependencies:**
```python
if pipeline_output.circular_dependencies:
    print("Tables with circular FKs (handle with deferral):")
    for dep in pipeline_output.circular_dependencies:
        print(f"  - {dep}")
```

### 3. Load Output from Saved File

```python
from src.pipeline.migration_pipeline import PipelineOutput

# Load previously saved output
migration_output = PipelineOutput.from_json("migration_output.json")

# Now use it in your data loading pipeline
loader = DataLoadingPipeline(migration_output)
result = loader.execute(
    source_connection_url="postgresql://...",
    target_connection_url="mysql://..."
)
```

## Best Practices

1. **Respect Execution Order**: Always load tables in the order specified by `execution_order` to avoid FK constraint violations

2. **Handle Circular Dependencies**: Use the `circular_dependencies` list to identify tables where FKs are deferred (applied after all data is loaded)

3. **Transaction Management**: Consider wrapping CREATE TABLE and data loads in transactions for atomicity

4. **Error Handling**: Catch and log errors per table, allowing partial success and rollback strategies

5. **Validation**: Validate row counts and implement data integrity checks before committing

6. **Logging**: Track metrics for each table (rows extracted, loaded, failed) for auditing

## Example: Minimal Data Loading Implementation

```python
from src.pipeline.migration_pipeline import PipelineOutput
from src.pipeline.data_loading_pipeline import DataLoadingPipeline

def migrate_database(source_url: str, target_url: str, migration_json: str):
    """Complete end-to-end migration"""
    
    # Step 1: Load schema migration output
    migration_output = PipelineOutput.from_json(migration_json)
    
    # Step 2: Initialize data loading
    loader = DataLoadingPipeline(migration_output)
    
    # Step 3: Execute data loading
    result = loader.execute(source_url, target_url)
    
    # Step 4: Report results
    print(f"Tables created: {len(result.tables_created)}")
    print(f"Rows loaded: {result.total_rows_loaded}")
    print(f"Rows failed: {result.total_rows_failed}")
    
    if result.errors:
        print("Errors:")
        for error in result.errors:
            print(f"  - {error}")
    
    return result

# Usage
result = migrate_database(
    source_url="postgresql://localhost/source",
    target_url="mysql://localhost/target",
    migration_json="migration_output.json"
)
```

## Questions?

The `PipelineOutput` object contains everything you need to implement data loading. Check the comments in `src/pipeline/migration_pipeline.py` for detailed field documentation.

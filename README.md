# Database Migration Engine

A production-grade, extensible database schema and data migration pipeline supporting PostgreSQL, MySQL, Microsoft SQL Server, and Oracle databases.

## Overview

This project is organized as a **two-phase pipeline**:

### Phase 1: Schema Migration (Implemented)
Extracts database schema from source, converts it to target database type, and generates DDL statements.

**Input**: Source database connection URL  
**Output**: DDL statements + schema metadata in JSON format

### Phase 2: Data Loading (Extensible)
Takes Phase 1 output and loads data from source to target database following foreign key dependencies.

**Input**: Phase 1 output JSON + target database connection  
**Output**: Loading metrics and execution results

## Quick Start

### Phase 1: Generate Schema Migration

```bash
python run_migration.py \
  --source postgresql://user:password@localhost:5432/source_db \
  --source-type postgres \
  --target-type mysql \
  --output migration_output.json
```

Or in Python:

```python
from src.pipeline.migration_pipeline import MigrationPipeline, PipelineInput, DatabaseType

pipeline = MigrationPipeline()
input_config = PipelineInput(
    source_connection_url="postgresql://user:pass@localhost/db",
    source_db_type=DatabaseType.POSTGRES,
    target_db_type=DatabaseType.MYSQL
)
output = pipeline.execute(input_config)
output.to_json("migration_output.json")
```

### Phase 2: Extend with Data Loading

See `docs/DATA_LOADING_GUIDE.md` for detailed instructions on implementing the data loading phase.

## Folder Structure

```
src/
  ├── pipeline/              # Pipeline orchestrators
  │   ├── migration_pipeline.py       # Phase 1: Schema migration (unified pipeline)
  │   └── data_loading_pipeline.py    # Phase 2: Your data loading implementation
  ├── core/                  # Core modules
  │   ├── models.py          # Data models
  │   ├── extractor.py       # Schema extraction
  │   ├── canonical_form_converter.py
  │   ├── target_form_converter.py
  │   ├── dag_builder.py     # Dependency analysis
  │   └── fk_deferral.py     # Circular FK handling
  └── utils/                 # Utility modules
      └── mapping_loader.py  # Type mappings

docs/
  ├── QUICK_START.md         # Getting started guide
  ├── ARCHITECTURE.md        # System design and structure
  ├── DATA_LOADING_GUIDE.md  # How to extend with data loading
  └── INTEGRATION_CHECKLIST.md # Checklist for Phase 2 implementation

examples/
  └── usage_examples.py      # Code examples

canonical_form/
  └── rules/                 # Type mapping YAML files
      ├── source_mappings/
      └── target_mappings/
```

## Supported Databases

| Database | Phase 1 | Phase 2 |
|----------|---------|---------|
| PostgreSQL | ✓ | — |
| MySQL | ✓ | — |
| SQL Server (MSSQL) | ✓ | — |
| Oracle | ✓ | — |

*Phase 2 to be implemented by extending the pipeline*

## Key Features

### Phase 1: Schema Migration

- ✓ **Multi-database support** - Extract from any source DB
- ✓ **Type mapping** - Canonical form + database-specific conversion
- ✓ **Dependency analysis** - Topological sort of tables
- ✓ **Circular FK handling** - Automatic deferral of problematic FKs
- ✓ **DDL generation** - Database-specific CREATE TABLE and ALTER TABLE statements
- ✓ **Metadata export** - Full schema structure for downstream processing
- ✓ **Error handling** - Comprehensive error collection and reporting

### Phase 2: Data Loading (Your Extension)

The output from Phase 1 provides everything needed to build Phase 2:

- **DDL Statements** - Execute to create tables in target DB
- **Schema Metadata** - Full column definitions, types, constraints
- **Execution Order** - Table load order respecting foreign keys
- **Circular Dependencies** - Tables with deferred FK constraints

## Pipeline Input/Output

### Input: `PipelineInput`

```python
@dataclass
class PipelineInput:
    source_connection_url: str      # "postgresql://user:pass@host/db"
    source_db_type: DatabaseType    # 'postgres', 'mysql', 'mssql', 'oracle'
    target_db_type: DatabaseType    # 'postgres', 'mysql', 'mssql', 'oracle'
    rules_path: Optional[str]        # Custom type mapping rules path
    schema_filter: Optional[List[str]]  # Specific schemas to migrate
    table_filter: Optional[List[str]]   # Specific tables to migrate
```

### Output: `PipelineOutput`

```python
@dataclass
class PipelineOutput:
    ddl_statements: List[DDLStatement]  # CREATE TABLE, ALTER TABLE FK
    source_db_type: str
    target_db_type: str
    schema_count: int
    table_count: int
    schema_metadata: Dict[str, Any]    # Full schema structure
    execution_order: List[str]         # Table order for loading
    circular_dependencies: List[str]   # Deferred FK tables
    errors: List[str]
    warnings: List[str]
```

## Documentation

- **[QUICK_START.md](docs/QUICK_START.md)** - Getting started with the pipeline
- **[ARCHITECTURE.md](docs/ARCHITECTURE.md)** - System design and module details
- **[DATA_LOADING_GUIDE.md](docs/DATA_LOADING_GUIDE.md)** - How to implement Phase 2 (data loading)
- **[INTEGRATION_CHECKLIST.md](docs/INTEGRATION_CHECKLIST.md)** - Checklist for Phase 2 implementation

## Installation

```bash
pip install -r requirements.txt
```

## Usage Examples

See [examples/usage_examples.py](examples/usage_examples.py) for detailed code examples.

## Architecture Overview

```
Phase 1: Schema Migration
├─ Extract Schema (source DB)
├─ Canonical Conversion
├─ Type Mapping
├─ Dependency Analysis (DAG)
├─ FK Deferral Analysis
└─ DDL Generation
    ↓
    PipelineOutput (JSON)
    ↓
Phase 2: Data Loading (Your Implementation)
├─ Parse DDL Statements
├─ Create Tables
├─ Extract & Transform Data
└─ Load Data + Deferred FKs
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed architecture documentation.

## Extending for Data Loading

To implement Phase 2 (data loading):

1. Read [docs/DATA_LOADING_GUIDE.md](docs/DATA_LOADING_GUIDE.md)
2. Create `src/pipeline/data_loading_pipeline.py`
3. Implement `DataLoadingPipeline` class
4. Use `PipelineOutput` from Phase 1 as your input
5. Follow the [INTEGRATION_CHECKLIST.md](docs/INTEGRATION_CHECKLIST.md)

## Type Mappings

Type mappings are defined in YAML format:

- **Source Mappings**: `canonical_form/rules/source_mappings/{db_type}.yaml`
  - Maps source DB types to canonical types
  - Example: `INT` → `CANONICAL_INTEGER`

- **Target Mappings**: `canonical_form/rules/target_mappings/{db_type}.yaml`
  - Maps canonical types to target DB types
  - Example: `CANONICAL_INTEGER` → `INT` (MySQL), `INTEGER` (PostgreSQL)

Customize by editing the YAML files.

## Performance Considerations

- Uses SQLAlchemy for database abstraction
- Singleton mapping loader caches YAML files
- Supports batch processing for large schemas
- Memory-efficient streaming for large result sets

## Error Handling

The pipeline collects all errors and warnings:

```python
output = pipeline.execute(input_config)

if output.errors:
    for error in output.errors:
        print(f"Error: {error}")

if output.warnings:
    for warning in output.warnings:
        print(f"Warning: {warning}")
```

## Testing

Run tests with:

```bash
python -m pytest tests/
```

## Contributing

When extending the pipeline:

1. Follow the existing module structure
2. Add comprehensive docstrings
3. Include type hints
4. Write tests for new functionality
5. Update documentation

## Future Phases

- **Phase 3**: Data validation and reconciliation
- **Phase 4**: Index and constraint optimization
- **Phase 5**: Performance monitoring and tuning

## License

[Add your license information]

## Support

For questions or issues:
1. Check [docs/QUICK_START.md](docs/QUICK_START.md)
2. Review [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
3. See [examples/usage_examples.py](examples/usage_examples.py)
4. Consult docstrings in source code

# Production Folder Structure

```
DB_Migration_Engine/
├── src/                          # Source code
│   ├── __init__.py
│   ├── core/                     # Core modules (reusable components)
│   │   ├── __init__.py
│   │   ├── models.py             # Data models (Database, Schema, Table, etc.)
│   │   ├── extractor.py          # Schema extraction from source DB
│   │   ├── canonical_form_converter.py
│   │   ├── target_form_converter.py
│   │   ├── dag_builder.py        # Dependency graph builder
│   │   ├── fk_deferral.py        # FK deferral analyzer
│   │   ├── fk_sql_generator.py   # Database-specific FK SQL generation
│   │   └── deferred_fk_registry.py
│   │
│   ├── pipeline/                 # Main pipeline orchestrators
│   │   ├── __init__.py
│   │   ├── migration_pipeline.py # Schema migration pipeline (Phase 1)
│   │   └── data_loading_pipeline.py # Data loading pipeline (Phase 2) - YOUR EXTENSION
│   │
│   ├── utils/                    # Utility modules
│   │   ├── __init__.py
│   │   ├── mapping_loader.py     # YAML mapping file loader
│   │   └── validators.py         # Data validation utilities
│   │
│   └── config/                   # Configuration
│       ├── __init__.py
│       └── settings.py           # Configuration settings
│
├── canonical_form/               # Type mapping rules
│   └── rules/
│       ├── features.yaml
│       ├── policy_template.yaml
│       ├── source_mappings/      # Source DB -> Canonical type mappings
│       │   ├── mssql.yaml
│       │   ├── mysql.yaml
│       │   ├── oracle.yaml
│       │   └── postgres.yaml
│       └── target_mappings/      # Canonical -> Target DB type mappings
│           ├── mssql.yaml
│           ├── mysql.yaml
│           ├── oracle.yaml
│           └── postgres.yaml
│
├── tests/                        # Test suite
│   ├── __init__.py
│   ├── unit/                     # Unit tests for individual modules
│   │   ├── test_models.py
│   │   ├── test_extractor.py
│   │   └── ...
│   └── integration/              # Integration tests for pipeline stages
│       ├── test_schema_migration.py
│       └── test_end_to_end.py
│
├── docs/                         # Documentation
│   ├── ARCHITECTURE.md           # This file
│   ├── DATA_LOADING_GUIDE.md     # Guide for extending to data loading
│   ├── API.md                    # API documentation
│   └── TROUBLESHOOTING.md        # Common issues and solutions
│
├── examples/                     # Usage examples
│   ├── usage_examples.py         # Standalone examples
│   └── migration_output.json     # Sample output file
│
├── requirements.txt              # Python dependencies
├── README.md                     # Project overview
└── run_migration.py              # Entry point script
```

## Architecture Overview

### Phase 1: Schema Migration Pipeline (Existing)

**Location**: `src/pipeline/migration_pipeline.py`

The unified pipeline that orchestrates all schema migration steps:

```
Input (PipelineInput)
    │
    ├─→ Step 1: Extract Schema
    │       │ Uses: SchemaExtractor (src/core/extractor.py)
    │       │ Output: Database object with raw schema
    │
    ├─→ Step 2: Canonical Conversion
    │       │ Uses: CanonicalFormConverter (src/core/canonical_form_converter.py)
    │       │ Output: Database-agnostic schema
    │
    ├─→ Step 3: Analyze Dependencies
    │       │ Uses: DependencyDAG (src/core/dag_builder.py)
    │       │ Output: Execution order, cycle detection
    │
    ├─→ Step 4: FK Deferral Analysis
    │       │ Uses: FKDeferralAnalyzer (src/core/fk_deferral.py)
    │       │ Output: List of deferred foreign keys
    │
    ├─→ Step 5: Target Conversion
    │       │ Uses: TargetFormConverter (src/core/target_form_converter.py)
    │       │ Output: Target DB-specific schema
    │
    └─→ Step 6: DDL Generation
            │ Uses: FKSQLGenerator (src/core/fk_sql_generator.py)
            │ Output: PipelineOutput with DDL statements
                ↓
            Output (PipelineOutput)
```

### Phase 2: Data Loading Pipeline (Your Extension)

**Location**: `src/pipeline/data_loading_pipeline.py` (to be created)

Your implementation will:

1. **Parse DDL Statements**: Extract CREATE TABLE and ALTER TABLE statements from PipelineOutput
2. **Create Tables**: Execute DDL in target database
3. **Extract Data**: Query source database using schema metadata
4. **Transform**: Apply any necessary transformations
5. **Load**: Insert data into target tables in execution order
6. **Apply FKs**: Execute deferred ALTER TABLE statements

**Output**: `DataLoadingOutput` with metrics, row counts, and execution status

### Core Modules (Reusable Components)

#### `src/core/models.py`
Data models representing database structures:
- `Database`: Container for schemas
- `Schema`: Container for tables
- `Table`: Contains columns, PKs, FKs
- `Column`: Individual column definition
- `ForeignKey`: FK relationship definition

#### `src/core/extractor.py`
Extracts raw schema from source database:
- Uses SQLAlchemy to connect to any supported DB
- Parses tables, columns, constraints
- Returns populated `Database` object

#### `src/core/canonical_form_converter.py`
Converts source DB types to canonical (database-agnostic) types:
- Loads type mappings from YAML (src/canonical_form/rules/source_mappings/)
- Maps PostgreSQL INT → CANONICAL_INTEGER, etc.
- Handles type-specific metadata

#### `src/core/target_form_converter.py`
Converts canonical types to target DB types:
- Loads type mappings from YAML (src/canonical_form/rules/target_mappings/)
- Maps CANONICAL_INTEGER → MySQL INT, PostgreSQL INTEGER, etc.
- Database-specific type syntax

#### `src/core/dag_builder.py`
Builds dependency graph from foreign keys:
- Creates directed graph (table → dependencies)
- Detects circular dependencies
- Generates topological sort (execution order)

#### `src/core/fk_deferral.py`
Analyzes and handles circular foreign keys:
- Identifies circular FK patterns
- Marks FKs for deferred creation
- Returns list of DeferredFK objects

#### `src/core/fk_sql_generator.py`
Generates database-specific FK SQL:
- PostgreSQL: `ALTER TABLE ... ADD CONSTRAINT ...`
- MySQL: `ALTER TABLE ... ADD FOREIGN KEY ...`
- MSSQL: `ALTER TABLE ... ADD CONSTRAINT ... FOREIGN KEY ...`
- Oracle: `ALTER TABLE ... ADD CONSTRAINT ... FOREIGN KEY ...`

### Utility Modules

#### `src/utils/mapping_loader.py`
Singleton loader for YAML type mappings:
- Caches loaded mappings for performance
- Provides centralized access to mapping files
- Auto-detects rules directory path

### Input/Output Contracts

#### Input: `PipelineInput`
```python
@dataclass
class PipelineInput:
    source_connection_url: str      # "postgresql://user:pass@host/db"
    source_db_type: DatabaseType    # 'postgres', 'mysql', 'mssql', 'oracle'
    target_db_type: DatabaseType    # 'postgres', 'mysql', 'mssql', 'oracle'
    rules_path: Optional[str]        # Custom rules path
    schema_filter: Optional[List[str]]  # Migrate specific schemas only
    table_filter: Optional[List[str]]   # Migrate specific tables only
```

#### Output: `PipelineOutput`
```python
@dataclass
class PipelineOutput:
    ddl_statements: List[DDLStatement]  # CREATE TABLE, ALTER TABLE FK
    source_db_type: str
    target_db_type: str
    schema_count: int
    table_count: int
    schema_metadata: Dict[str, Any]    # Full structure info
    execution_order: List[str]         # Table order for data loading
    circular_dependencies: List[str]   # Tables with deferred FKs
    errors: List[str]
    warnings: List[str]
```

Each `DDLStatement`:
```python
@dataclass
class DDLStatement:
    statement_type: str      # 'CREATE_TABLE' or 'ALTER_TABLE_FK'
    database: str
    schema: str
    table: str
    statement: str           # Actual SQL
    execution_order: int
    dependencies: List[str]  # Tables this depends on
```

## How to Extend for Data Loading

See `docs/DATA_LOADING_GUIDE.md` for detailed instructions on building Phase 2.

### Key Extension Points

1. **Create `src/pipeline/data_loading_pipeline.py`**
   - Define `DataLoadingOutput` dataclass for your results
   - Implement `DataLoadingPipeline` class
   - Use `PipelineOutput` as input

2. **Integrate with Phase 1**
   - Load output via `PipelineOutput.from_json()`
   - Use `execution_order` to load tables in dependency order
   - Use `schema_metadata` to access column definitions
   - Use `circular_dependencies` to handle deferred FKs

3. **Create entry point**
   - Implement `run_migration.py` that calls both phases
   - Handle transaction management across phases

## Data Flow Example

```python
# Phase 1: Schema Migration
pipeline = MigrationPipeline()
input_config = PipelineInput(
    source_connection_url="postgresql://...",
    source_db_type=DatabaseType.POSTGRES,
    target_db_type=DatabaseType.MYSQL
)
phase1_output = pipeline.execute(input_config)
phase1_output.to_json("migration_output.json")

# Phase 2: Data Loading (Your extension)
loader = DataLoadingPipeline(phase1_output)
phase2_output = loader.execute(
    source_connection_url="postgresql://...",
    target_connection_url="mysql://..."
)

# Complete!
print(f"Loaded {phase2_output.total_rows_loaded} rows")
```

## Configuration

Type mappings are stored in YAML files under `canonical_form/rules/`:

- **Source Mappings**: `source_mappings/{db_type}.yaml`
  - Maps source DB types to canonical types
  - Example: `INT` → `CANONICAL_INTEGER`

- **Target Mappings**: `target_mappings/{db_type}.yaml`
  - Maps canonical types to target DB types
  - Example: `CANONICAL_INTEGER` → `INT` (MySQL), `INTEGER` (PostgreSQL)

## Testing

- **Unit tests**: `tests/unit/` - Test individual modules
- **Integration tests**: `tests/integration/` - Test complete pipeline

## Error Handling

Errors are collected in `PipelineOutput.errors`:
- Schema extraction failures
- Type mapping issues
- Circular dependency problems
- DDL generation failures

Check `output.errors` after execution to handle failures gracefully.

## Future Enhancements

Future phases could extend this:
- **Phase 3**: Data validation and reconciliation
- **Phase 4**: Index and constraint optimization
- **Phase 5**: Performance tuning and monitoring

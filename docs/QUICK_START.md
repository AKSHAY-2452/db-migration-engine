# Quick Start Guide

## Installation

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Verify installation**
   ```bash
   python -c "from src.pipeline.migration_pipeline import MigrationPipeline; print('✓ Installation successful')"
   ```

## Phase 1: Schema Migration

### Basic Usage (CLI)

```bash
python run_migration.py \
  --source postgresql://user:password@localhost:5432/source_db \
  --source-type postgres \
  --target-type mysql \
  --output migration_output.json
```

### Python Usage

```python
from src.pipeline.migration_pipeline import MigrationPipeline, PipelineInput, DatabaseType

# Initialize pipeline
pipeline = MigrationPipeline()

# Configure migration
input_config = PipelineInput(
    source_connection_url="postgresql://user:password@localhost:5432/mydb",
    source_db_type=DatabaseType.POSTGRES,
    target_db_type=DatabaseType.MYSQL
)

# Execute
output = pipeline.execute(input_config)

# Save for data loading phase
output.to_json("migration_output.json")

# Inspect results
print(f"Tables: {output.table_count}")
print(f"DDL Statements: {len(output.ddl_statements)}")
print(f"Execution Order: {output.execution_order}")
```

## Phase 2: Data Loading (For Your Colleague)

### Loading Previously Generated Output

```python
from src.pipeline.migration_pipeline import PipelineOutput

# Load the output from Phase 1
migration_output = PipelineOutput.from_json("migration_output.json")

# Now use it in data loading pipeline
# See docs/DATA_LOADING_GUIDE.md for complete instructions
```

### Key Information Available

The `migration_output` contains:

- **DDL Statements**: `output.ddl_statements` - All CREATE TABLE and deferred FK ALTER TABLE statements
- **Schema Metadata**: `output.schema_metadata` - Full structure (columns, types, constraints)
- **Execution Order**: `output.execution_order` - Table load order (respects foreign keys)
- **Circular Dependencies**: `output.circular_dependencies` - Tables with deferred FKs

### Example Data Loading Implementation

```python
from src.pipeline.migration_pipeline import PipelineOutput

# Load Phase 1 output
migration_output = PipelineOutput.from_json("migration_output.json")

# Connect to databases
source_conn = get_source_connection()
target_conn = get_target_connection()

# Create tables (Phase 1 output)
for stmt in migration_output.ddl_statements:
    if stmt.statement_type == 'CREATE_TABLE':
        target_conn.execute(stmt.statement)

# Load data in execution order
for table_name in migration_output.execution_order:
    # Get table structure
    table_info = None
    for schema_info in migration_output.schema_metadata.values():
        for tbl in schema_info['tables']:
            if tbl['name'] == table_name:
                table_info = tbl
                break
    
    if table_info:
        # Extract from source
        rows = source_conn.query(f"SELECT * FROM {table_name}")
        
        # Load to target
        target_conn.insert(table_name, rows)

# Apply deferred foreign keys
for stmt in migration_output.ddl_statements:
    if stmt.statement_type == 'ALTER_TABLE_FK':
        target_conn.execute(stmt.statement)
```

## Project Structure

```
src/
  ├── pipeline/
  │   └── migration_pipeline.py    # Main orchestrator (Phase 1)
  ├── core/
  │   ├── extractor.py             # Schema extraction
  │   ├── canonical_form_converter.py
  │   ├── target_form_converter.py
  │   ├── dag_builder.py           # Dependency analysis
  │   ├── fk_deferral.py           # Circular FK handling
  │   └── fk_sql_generator.py      # Database-specific SQL
  └── utils/
      └── mapping_loader.py        # Type mapping loader

docs/
  ├── ARCHITECTURE.md              # System design
  ├── DATA_LOADING_GUIDE.md        # Extension guide for data loading
  └── ...

examples/
  └── usage_examples.py            # Code examples
```

## Supported Databases

- PostgreSQL
- MySQL
- Microsoft SQL Server (MSSQL)
- Oracle

## Type Mappings

Type mappings are stored in `canonical_form/rules/`:

- **Source Mappings**: Convert source DB types to canonical form
  - Location: `canonical_form/rules/source_mappings/{db_type}.yaml`
  
- **Target Mappings**: Convert canonical form to target DB types
  - Location: `canonical_form/rules/target_mappings/{db_type}.yaml`

To customize mappings, edit the YAML files.

## Common Tasks

### Migrate specific schemas only

```python
input_config = PipelineInput(
    source_connection_url="...",
    source_db_type=DatabaseType.POSTGRES,
    target_db_type=DatabaseType.MYSQL,
    schema_filter=["public", "analytics"]  # Only these schemas
)
```

### Migrate specific tables only

```python
input_config = PipelineInput(
    source_connection_url="...",
    source_db_type=DatabaseType.POSTGRES,
    target_db_type=DatabaseType.MYSQL,
    table_filter=["users", "orders", "products"]  # Only these tables
)
```

### Inspect DDL statements

```python
output = pipeline.execute(input_config)

for stmt in output.ddl_statements:
    print(f"{stmt.statement_type}: {stmt.schema}.{stmt.table}")
    print(stmt.statement)
    print()
```

### Check for circular dependencies

```python
output = pipeline.execute(input_config)

if output.circular_dependencies:
    print("Circular FKs (will be deferred):")
    for dep in output.circular_dependencies:
        print(f"  - {dep}")
```

### Get table execution order

```python
output = pipeline.execute(input_config)

print("Load tables in this order:")
for i, table in enumerate(output.execution_order, 1):
    print(f"  {i}. {table}")
```

## Troubleshooting

### Import Errors

If you get import errors:
1. Verify you're in the project root directory
2. Check Python path: `python -c "import sys; print(sys.path)"`
3. Install dependencies: `pip install -r requirements.txt`

### Connection Errors

- Verify database connection string is correct
- Check database is accessible from your machine
- Verify credentials are valid

### Missing Mapping Files

- Verify `canonical_form/rules/` directory exists
- Check mapping YAML files are present for your database types

## Next Steps

1. ✓ **Phase 1 Complete** - Schema migration pipeline ready
2. → **Phase 2** - Implement data loading pipeline
   - See `docs/DATA_LOADING_GUIDE.md`
   - Use `migration_output.json` as input
   - Implement `src/pipeline/data_loading_pipeline.py`

3. **Phase 3+** - Future enhancements (indexes, validation, optimization)

## Support

For detailed documentation:
- API: See docstrings in `src/pipeline/migration_pipeline.py`
- Architecture: See `docs/ARCHITECTURE.md`
- Data Loading: See `docs/DATA_LOADING_GUIDE.md`
- Examples: See `examples/usage_examples.py`

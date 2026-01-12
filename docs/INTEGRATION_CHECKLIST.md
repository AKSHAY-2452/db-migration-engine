# Data Loading Pipeline Integration Checklist

Use this checklist when implementing the data loading phase (Phase 2) to ensure proper integration with the schema migration output.

## Pre-Integration Setup

- [ ] Read `docs/DATA_LOADING_GUIDE.md`
- [ ] Read `docs/ARCHITECTURE.md` - Architecture Overview section
- [ ] Review `src/pipeline/migration_pipeline.py` - Understand `PipelineOutput` and `DDLStatement` structures
- [ ] Review examples in `examples/usage_examples.py`

## Input Contract Implementation

Your data loading pipeline will receive a `PipelineOutput` object. Ensure you:

- [ ] Load output from JSON file using `PipelineOutput.from_json(filepath)`
- [ ] Verify `output.errors` is empty before proceeding
- [ ] Log `output.warnings` for visibility
- [ ] Check `output.circular_dependencies` length > 0 to identify FK deferral needs

## DDL Statement Processing

- [ ] Filter statements by `statement_type`:
  - [ ] Extract all `CREATE_TABLE` statements for table creation
  - [ ] Extract all `ALTER_TABLE_FK` statements for deferred FKs
- [ ] Parse SQL statements correctly for target database type
- [ ] Handle schema/table name quoting appropriately:
  - [ ] PostgreSQL: `schema.table`
  - [ ] MySQL: `` `schema`.`table` ``
  - [ ] MSSQL: `[schema].[table]`
  - [ ] Oracle: `schema.table`

## Table Creation Phase

- [ ] Create target database connection with proper isolation level
- [ ] Begin transaction (consider SAVEPOINT for error recovery)
- [ ] Execute `CREATE_TABLE` statements in order provided by `execution_order`
- [ ] Verify table creation success (query information schema)
- [ ] Log created tables for audit trail
- [ ] Rollback on error or commit successfully

## Data Extraction Phase

- [ ] Create source database connection
- [ ] Access table structure from `output.schema_metadata`:
  ```python
  for schema_name, schema_info in output.schema_metadata.items():
      for table_info in schema_info['tables']:
          columns = [col['name'] for col in table_info['columns']]
          primary_key = table_info['primary_key']
  ```
- [ ] Query source for row counts (for verification later)
- [ ] Handle large tables:
  - [ ] Implement batching/pagination
  - [ ] Consider memory constraints
  - [ ] Log progress periodically

## Data Transformation Phase (Optional)

- [ ] Map column names if needed
- [ ] Handle type conversions:
  - [ ] String encodings
  - [ ] Date/time formats
  - [ ] Numeric precision
- [ ] Apply business logic transformations if required
- [ ] Validate data against target column constraints

## Data Loading Phase

### Critical: Respect Execution Order

- [ ] **MUST** load tables in order specified by `output.execution_order`
  ```python
  for table_name in output.execution_order:
      load_table_data(table_name)
  ```
- [ ] This prevents foreign key constraint violations during load
- [ ] Tables with circular FKs will have deferred constraint creation

### Loading Process

- [ ] Begin transaction
- [ ] For each table in execution order:
  - [ ] Extract column list from `schema_metadata`
  - [ ] Execute INSERT statements in batches
  - [ ] Track rows inserted vs. rows failed
  - [ ] Log progress and any errors
  - [ ] Continue on error or stop? (Define strategy)
- [ ] Commit transaction on success

### Error Handling

- [ ] Catch constraint violations
- [ ] Catch type conversion errors
- [ ] Catch NULL constraint violations
- [ ] Decide: Continue on error or rollback?
- [ ] Log detailed error information for troubleshooting

## Deferred Foreign Key Application Phase

- [ ] Filter `output.ddl_statements` for `statement_type == 'ALTER_TABLE_FK'`
- [ ] Execute all deferred FK statements after data load completes
- [ ] Verify FK constraints are active:
  ```sql
  -- PostgreSQL
  SELECT constraint_name FROM information_schema.table_constraints
  WHERE constraint_type = 'FOREIGN KEY'
  
  -- MySQL
  SELECT CONSTRAINT_NAME FROM information_schema.KEY_COLUMN_USAGE
  WHERE REFERENCED_TABLE_NAME IS NOT NULL
  ```
- [ ] Log FK creation results

## Validation & Verification

- [ ] Verify row counts match source:
  ```python
  for table_name in output.execution_order:
      source_count = get_source_count(table_name)
      target_count = get_target_count(table_name)
      assert source_count == target_count, f"Row count mismatch for {table_name}"
  ```

- [ ] Verify primary key uniqueness:
  - [ ] Query for duplicate PKs
  - [ ] Log any issues

- [ ] Verify foreign key relationships:
  - [ ] Sample query with JOIN across FKs
  - [ ] Verify referential integrity

- [ ] Verify column data types in target:
  - [ ] Type conversion correctness
  - [ ] Range/precision compliance

- [ ] Test application queries:
  - [ ] Run sample queries from source
  - [ ] Compare results with target

## Output Contract

Your data loading phase should produce output containing:

```python
@dataclass
class DataLoadingOutput:
    migration_output: PipelineOutput  # Reference Phase 1
    metrics: List[DataLoadingMetrics]  # Per-table metrics
    total_rows_loaded: int
    total_rows_failed: int
    execution_time_seconds: float
    tables_created: List[str]
    tables_failed: List[str]
    errors: List[str]
    warnings: List[str]
```

- [ ] Populate all fields accurately
- [ ] Include detailed metrics for each table
- [ ] Log all errors for troubleshooting
- [ ] Record execution time for performance analysis

## Documentation & Handoff

- [ ] Document any custom transformations
- [ ] Document error handling strategy:
  - [ ] Continue on error vs. fail-fast?
  - [ ] Rollback behavior
  - [ ] Retry logic

- [ ] Document assumptions:
  - [ ] Column mapping rules
  - [ ] Type conversion rules
  - [ ] NULL handling
  - [ ] Default value handling

- [ ] Create example usage:
  ```python
  loader = DataLoadingPipeline(migration_output)
  result = loader.execute(source_url, target_url)
  print(f"Loaded {result.total_rows_loaded} rows")
  ```

- [ ] Add to `examples/usage_examples.py`

## Testing Strategy

- [ ] Unit tests:
  - [ ] Test connection pooling
  - [ ] Test SQL statement generation
  - [ ] Test data type mappings

- [ ] Integration tests:
  - [ ] Test with small sample databases
  - [ ] Test with different database combinations:
    - [ ] PostgreSQL → MySQL
    - [ ] PostgreSQL → MSSQL
    - [ ] MSSQL → MySQL
    - [ ] Oracle → PostgreSQL
  - [ ] Test with circular FK scenarios

- [ ] Performance tests:
  - [ ] Test with large tables (1M+ rows)
  - [ ] Measure memory usage
  - [ ] Optimize batch sizes if needed

## Deployment Checklist

- [ ] Code review completed
- [ ] All tests passing
- [ ] Documentation complete and reviewed
- [ ] Error handling comprehensive
- [ ] Logging adequate
- [ ] Performance acceptable
- [ ] Backward compatibility verified (if applicable)
- [ ] Rollback procedure documented

## Post-Implementation

- [ ] Monitor first migrations closely
- [ ] Collect feedback from users
- [ ] Optimize based on performance metrics
- [ ] Update documentation with lessons learned
- [ ] Plan Phase 3: Data validation and reconciliation

## Troubleshooting Reference

If you encounter issues:

1. **FK Constraint Violations During Load**
   - Check `output.execution_order` - you must follow it
   - Check `output.circular_dependencies` - these need deferred FK handling

2. **Row Count Mismatches**
   - Check for data filtering in transformation phase
   - Verify NULL handling matches source

3. **Type Conversion Errors**
   - Review type mappings in output.schema_metadata
   - Check target database type expectations
   - Verify precision/scale handling

4. **Memory Issues with Large Tables**
   - Implement batched inserts
   - Process tables sequentially, not all at once
   - Consider streaming approach

5. **Performance Issues**
   - Batch size optimization (typically 1000-10000 rows)
   - Index creation timing (before or after load?)
   - Connection pooling tuning

## Contact / Questions

If you need more information:
- Check `docs/DATA_LOADING_GUIDE.md` for detailed integration guide
- Check `docs/ARCHITECTURE.md` for system design details
- Review docstrings in `src/pipeline/migration_pipeline.py`
- Check example in `examples/usage_examples.py`

---

**Status**: ⬜ Not Started | 🟨 In Progress | ✅ Complete

Last Updated: [Date when completed]
Completed By: [Your name/team]

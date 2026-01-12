# Bug Tracking & Fix Roadmap

## Critical Bugs Identified

### BUG #1: Inverted Execution Order
**Severity**: CRITICAL  
**Impact**: DDL execution will FAIL with FK constraint violations

**Current Output**:
```json
"execution_order": ["orders", "customers"]
```

**Expected Output**:
```json
"execution_order": ["customers", "orders"]
```

**Location**: `src/core/dag_builder.py` - `topological_sort()` method  
**Issue**: Topological sort is returning tables in reverse dependency order

**Fix Approach**:
- Check if `in_degree` calculation is inverted
- Or if queue initialization is backwards
- Verify algorithm against standard topological sort implementation

---

### BUG #2: Foreign Key DDL Not Generated
**Severity**: CRITICAL  
**Impact**: No FK constraints created in target database

**Current State**:
- ✅ FK metadata is extracted correctly
- ✅ FK metadata is stored in schema_metadata
- ❌ FK DDL statements are NOT generated

**Affected Code**:
- `src/pipeline/migration_pipeline.py` - `_step_generate_ddl()` method
- `src/core/fk_sql_generator.py` - `FKSQLGenerator` class (exists but unused)

**Evidence**: The `deferred_fks` list is created in `_step_fk_deferral_analysis()` but never used in DDL generation

**Fix Required**:
```python
# In _step_generate_ddl(), after generating table DDL:
if deferred_fks:
    for deferred_fk in deferred_fks:
        fk_sql = FKSQLGenerator.generate(
            schema_name=schema.name,
            deferred_fk=deferred_fk,
            target_db_type=target_type.value
        )
        # Add FKSQLStatement to self.output.ddl_statements
```

---

### BUG #3: SERIAL Not Mapped to Target Auto-Increment
**Severity**: CRITICAL  
**Impact**: Auto-increment columns become invalid in target DB

**Current Output**:
```sql
DEFAULT nextval('"public".customers_customer_id_seq'::regclass)
```

**Expected Outputs**:
- MySQL: `AUTO_INCREMENT`
- Oracle: `GENERATED ALWAYS AS IDENTITY`
- MSSQL: `IDENTITY(1,1)`

**Location**: `src/core/target_form_converter.py` - `_convert_column()` method

**Root Cause**: Type mapping rules not applied for default values with sequences

**Fix Required**:
- Detect `nextval()` pattern in default values
- Replace with target-specific syntax based on `self.target_db_type`
- Load replacement patterns from YAML mapping files

---

### BUG #4: PostgreSQL Type Casts Leaking Into Target
**Severity**: CRITICAL  
**Impact**: Generated DDL is syntactically invalid for target DB

**Occurrences**:
1. `nextval(...'::regclass)` - PostgreSQL sequence cast
2. `::character varying` - PostgreSQL type cast
3. Potentially other `::type` casts

**Location**: `src/core/target_form_converter.py` - Type conversion logic

**Fix Required**:
- Strip all `::typename` casts when converting to target DB
- Handle `::character varying` → just `VARCHAR`
- Replace `'...'::regclass` patterns with target equivalents

---

### BUG #5: UNIQUE Constraints Not Extracted/Generated
**Severity**: CRITICAL  
**Impact**: Data integrity constraint lost during migration

**Current State**:
- ❌ Extractor doesn't call `inspector.get_unique_constraints()`
- ❌ UNIQUE constraints not stored in Column or Table model
- ❌ No DDL generation for UNIQUE constraints

**Location**: 
- `src/core/extractor.py` - `extract()` method (missing unique constraint extraction)
- `src/core/models.py` - Column class (no unique property)
- `src/core/target_form_converter.py` - No UNIQUE constraint generation

**Fix Required**:
1. Add `unique: bool` property to Column class
2. In extractor, get unique constraints via:
   ```python
   unique_constraints = inspector.get_unique_constraints(table_name, schema=schema_name)
   ```
3. Mark columns as unique
4. In converter, generate:
   ```sql
   email VARCHAR(100) UNIQUE NOT NULL
   ```

---

### BUG #6: Indexes Not Extracted or Generated
**Severity**: HIGH  
**Impact**: Missing query indexes reduces performance

**Current State**:
- ⚠️ Extractor has code to extract indexes (partially)
- ❌ Index information not converted to Table model
- ❌ No DDL generation for CREATE INDEX

**Location**:
- `src/core/extractor.py` - Index extraction may be incomplete
- `src/core/models.py` - Table class (no indexes property)
- `src/pipeline/migration_pipeline.py` - No DDL generation for indexes

**Fix Required**:
1. Add `indexes: List[Index]` to Table model
2. Complete index extraction in extractor
3. Generate CREATE INDEX statements in DDL generation step

---

### BUG #7: Target-Specific Quote Styles Not Applied
**Severity**: MEDIUM  
**Impact**: DDL may be invalid in some databases

**Issue**:
- MySQL requires backticks: `` `table_name` ``
- Oracle uses no quotes or double quotes: `table_name` or `"TABLE_NAME"`
- MSSQL uses brackets: `[table_name]`

**Current Code**:
```python
f"CREATE TABLE IF NOT EXISTS `public`.`customers` ..."
# Always uses backticks, regardless of target
```

**Location**: `src/core/target_form_converter.py` - DDL generation

**Fix Required**:
- Apply quote style based on target_db_type
- Use mapping: MySQL→backticks, Oracle→no quotes, MSSQL→brackets

---

## Implementation Priority

### Phase 1: Execution (Critical - without this, nothing works)
1. **FIX #4**: Remove PostgreSQL type casts - 30 min
2. **FIX #1**: Fix topological sort order - 15 min  
3. **TEST**: Verify execution order is correct - 10 min

### Phase 2: Integrity (Critical - data correctness)
4. **FIX #2**: Add FK DDL generation - 1 hour
5. **FIX #3**: Map SERIAL to target auto-increment - 45 min
6. **FIX #5**: Extract and generate UNIQUE constraints - 1 hour

### Phase 3: Quality (High - completeness)
7. **FIX #6**: Extract and generate indexes - 1.5 hours
8. **FIX #7**: Apply target-specific quote styles - 30 min

### Phase 4: Validation
9. Test each target DB (MySQL, Oracle, MSSQL, PostgreSQL) - 2 hours
10. Document fixes and update test cases - 1 hour

---

## Code References

### Files to Modify
- `src/core/extractor.py` - Add UNIQUE/index extraction
- `src/core/models.py` - Add properties to Column/Table
- `src/core/target_form_converter.py` - Fix type conversion and quote styles
- `src/core/dag_builder.py` - Fix topological sort
- `src/pipeline/migration_pipeline.py` - Add FK DDL generation

### Files Already Defined But Unused
- `src/core/fk_sql_generator.py` - Already has FKSQLGenerator class (just needs to be called)

---

## Testing Strategy

After each fix:
1. Run `python test_migration.py` to extract and generate
2. Verify generated DDL with `Get-Content migration_output.json`
3. Manually execute DDL against target DB to verify it works
4. Check schema_metadata for completeness

---

## Success Criteria

✅ Execution order: customers → orders  
✅ FK constraint in orders table DDL  
✅ UNIQUE constraint on email column  
✅ No nextval() or PostgreSQL casts in target DDL  
✅ AUTO_INCREMENT in MySQL, IDENTITY in Oracle  
✅ CREATE INDEX statements present  
✅ All DDL statements execute successfully on target DB

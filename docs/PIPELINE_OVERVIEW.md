# Pipeline Overview & Visual Guide

## Pipeline Stages

### Phase 1: Schema Migration (Implemented)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         SCHEMA EXTRACTION PIPELINE                          │
├─────────────────────────────────────────────────────────────────────────────┤

STAGE 1: Extract Schema
┌──────────────────────────────┐
│ Source Database Connection   │
│ URL: postgresql://user:...   │
└──────────────────┬───────────┘
                   │
                   ↓
        ┌─────────────────────┐
        │ SQLAlchemy Inspector│
        │ - Read tables       │
        │ - Read columns      │
        │ - Read constraints  │
        └──────────┬──────────┘
                   │
                   ↓
        ┌──────────────────────────┐
        │ Database Object          │
        │ - Schemas[]              │
        │   - Tables[]             │
        │     - Columns[]          │
        │     - Primary Keys[]     │
        │     - Foreign Keys[]     │
        └──────────┬───────────────┘
                   │
                   ↓

STAGE 2: Canonical Conversion
┌──────────────────────────┐
│ Source Type Mappings     │
│ (YAML)                   │
│ postgres.yaml            │
│ - INT → CANONICAL_INT    │
│ - VARCHAR → CANONICAL_STR│
└──────────┬───────────────┘
           │
           ↓
  ┌────────────────────────────────┐
  │ CanonicalFormConverter          │
  │ - Convert all types             │
  │ - Normalize constraints         │
  │ - Handle DB-specific syntax     │
  └────────────┬───────────────────┘
               │
               ↓
      ┌─────────────────────┐
      │ Canonical Database  │
      │ (DB-agnostic form)  │
      └────────────┬────────┘
                   │
                   ↓

STAGE 3: Dependency Analysis
┌──────────────────────────┐
│ Foreign Keys             │
│ from all tables          │
└──────────┬───────────────┘
           │
           ↓
  ┌────────────────────────────────┐
  │ DependencyDAG                   │
  │ - Build graph from FKs          │
  │ - Detect cycles                 │
  │ - Topological sort              │
  └────────────┬───────────────────┘
               │
               ↓
      ┌──────────────────────────┐
      │ Execution Order          │
      │ users → orders → items   │
      │ (respects FK deps)       │
      └────────────┬─────────────┘
                   │
                   ↓

STAGE 4: FK Deferral Analysis
┌──────────────────────────┐
│ Circular Dependencies    │
│ Found by DAG             │
└──────────┬───────────────┘
           │
           ↓
  ┌────────────────────────────────┐
  │ FKDeferralAnalyzer              │
  │ - Identify circular FKs         │
  │ - Mark for deferred creation    │
  │ - Return DeferredFK list        │
  └────────────┬───────────────────┘
               │
               ↓
      ┌──────────────────────────┐
      │ Deferred FKs List        │
      │ FK objects to create     │
      │ after data load          │
      └────────────┬─────────────┘
                   │
                   ↓

STAGE 5: Target Type Conversion
┌──────────────────────────┐
│ Target Type Mappings     │
│ (YAML)                   │
│ mysql.yaml               │
│ - CANONICAL_INT → INT    │
│ - CANONICAL_STR → VARCHAR│
└──────────┬───────────────┘
           │
           ↓
  ┌────────────────────────────────┐
  │ TargetFormConverter             │
  │ - Convert canonical → target    │
  │ - Apply target DB syntax        │
  │ - Generate target types         │
  └────────────┬───────────────────┘
               │
               ↓
      ┌──────────────────────┐
      │ Target Database      │
      │ (MySQL-specific)     │
      └────────────┬─────────┘
                   │
                   ↓

STAGE 6: DDL Generation
┌──────────────────────────┐
│ Target DB Schema         │
│ + Target Type Mappings   │
└──────────┬───────────────┘
           │
           ↓
  ┌────────────────────────────────┐
  │ DDL Statement Generator         │
  │ - CREATE TABLE statements       │
  │ - ALTER TABLE FK statements     │
  │ - Database-specific syntax      │
  └────────────┬───────────────────┘
               │
               ↓
      ┌────────────────────────────┐
      │ PipelineOutput             │
      │ ✓ DDL Statements           │
      │ ✓ Schema Metadata          │
      │ ✓ Execution Order          │
      │ ✓ Circular Dependencies    │
      │ ✓ Error/Warning Lists      │
      └────────────┬───────────────┘
                   │
                   ↓
         ┌──────────────────┐
         │ Save to JSON     │
         │ migration_       │
         │ output.json      │
         └──────────────────┘

├─────────────────────────────────────────────────────────────────────────────┤
│ Output: migration_output.json with all Phase 1 results                      │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Phase 2: Data Loading (Your Implementation)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         DATA LOADING PIPELINE                               │
│                         (To be implemented)                                 │
├─────────────────────────────────────────────────────────────────────────────┤

INPUT: migration_output.json
┌────────────────────────┐
│ Load PipelineOutput    │
│ - DDL Statements       │
│ - Schema Metadata      │
│ - Execution Order      │
│ - Circular Deps        │
└────────────┬───────────┘
             │
             ↓

STAGE 1: Create Tables
┌────────────────────────┐
│ For each CREATE_TABLE  │
│ statement:             │
│ - Execute in target DB │
│ - Verify creation      │
│ - Log results          │
└────────────┬───────────┘
             │
             ↓

STAGE 2: Extract Data
┌────────────────────────┐
│ Source DB Connection   │
│ For each table:        │
│ - Query row count      │
│ - Extract data         │
│ - Apply transformations│
│ - Handle NULL values   │
└────────────┬───────────┘
             │
             ↓

STAGE 3: Load Data (In Execution Order)
┌────────────────────────────────┐
│ For each table in              │
│ execution_order:               │
│ 1. users                       │
│ 2. orders                      │
│ 3. order_items                 │
│ ...                            │
│                                │
│ For each table:                │
│ - Get columns from metadata    │
│ - Batch insert data            │
│ - Track success/failures       │
│ - Log row counts               │
└────────────┬───────────────────┘
             │
             ↓

STAGE 4: Apply Deferred FKs
┌────────────────────────┐
│ For each ALTER TABLE   │
│ statement:             │
│ - Execute in target DB │
│ - Verify constraints   │
│ - Log results          │
└────────────┬───────────┘
             │
             ↓

STAGE 5: Validation
┌────────────────────────┐
│ - Compare row counts   │
│ - Verify PK uniqueness │
│ - Test FK references   │
│ - Sample data checks   │
└────────────┬───────────┘
             │
             ↓

OUTPUT: DataLoadingOutput
┌──────────────────────────┐
│ Metrics:                 │
│ - Total rows loaded      │
│ - Per-table metrics      │
│ - Execution time         │
│ - Tables created         │
│ - Tables failed          │
│ - Errors/Warnings        │
└──────────────────────────┘

├─────────────────────────────────────────────────────────────────────────────┤
│ Output: DataLoadingOutput with results and metrics                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Data Flow Example

```python
┌─────────────────────────────────────────────────────────────────────────┐
│                        COMPLETE END-TO-END FLOW                          │
└─────────────────────────────────────────────────────────────────────────┘

1. PHASE 1: Schema Migration
   ┌────────────────────────────────┐
   │ MigrationPipeline.execute(     │
   │   source: PostgreSQL           │
   │   target: MySQL                │
   │ )                              │
   └────────────────┬───────────────┘
                    ↓
   ┌────────────────────────────────┐
   │ PipelineOutput                 │
   │ - ddl_statements[]             │
   │ - schema_metadata{}            │
   │ - execution_order[]            │
   │ - circular_dependencies[]      │
   └────────────────┬───────────────┘
                    ↓
   ┌────────────────────────────────┐
   │ output.to_json(                │
   │   "migration_output.json"      │
   │ )                              │
   └────────────────┬───────────────┘
                    ↓

2. PHASE 2: Data Loading (Your Implementation)
   ┌────────────────────────────────┐
   │ DataLoadingPipeline.execute(   │
   │   migration_output.json        │
   │   source: PostgreSQL           │
   │   target: MySQL                │
   │ )                              │
   └────────────────┬───────────────┘
                    ↓
   ┌────────────────────────────────┐
   │ DataLoadingOutput              │
   │ - metrics[]                    │
   │ - total_rows_loaded            │
   │ - tables_created[]             │
   │ - errors[]                     │
   └────────────────┬───────────────┘
                    ↓

3. RESULT
   ✓ MySQL database with all tables created
   ✓ Data loaded from PostgreSQL
   ✓ Foreign keys applied
   ✓ Metrics and statistics recorded
```

## Module Dependency Graph

```
┌─────────────────────────────────────────────────┐
│            MigrationPipeline                    │
│          (Orchestrator - Phase 1)               │
└──┬──────────────────────────────┬─────────┬────┘
   │                              │         │
   ↓                              ↓         ↓
┌──────────────┐    ┌──────────────────┐  ┌──────────────────┐
│ Extractor    │    │ CanonicalForm    │  │ TargetForm       │
│              │    │ Converter        │  │ Converter        │
└──┬───────────┘    └──┬───────────────┘  └──┬───────────────┘
   │                   │                      │
   └─────────┬─────────┴──────────┬───────────┘
             │                    │
             ↓                    ↓
        ┌──────────┐         ┌──────────────┐
        │ Models   │         │ MappingLoader│
        │          │         │              │
        └──────────┘         └──────────────┘
                                    │
                                    ↓
                            ┌──────────────┐
                            │ YAML Files   │
                            │ mappings/    │
                            └──────────────┘

┌──────────────────────────────────────────────┐
│            DependencyDAG                     │
│        (Dependency Analysis)                 │
└─────────────────────────────────────────────┘

┌──────────────────────────────────────────────┐
│         FKDeferralAnalyzer                   │
│      (Circular FK Detection)                 │
└─────────────────────────────────────────────┘

┌──────────────────────────────────────────────┐
│         FKSQLGenerator                       │
│    (Database-specific FK SQL)                │
└─────────────────────────────────────────────┘
```

## Key Transition Points

### Phase 1 → Phase 2 Handoff

```
Phase 1 Output                      Phase 2 Input
┌──────────────────────────┐    ┌──────────────────────────┐
│ PipelineOutput           │    │ DataLoadingPipeline      │
├──────────────────────────┤    ├──────────────────────────┤
│ ✓ ddl_statements[]       │ →  │ ✓ Load JSON              │
│   - CREATE_TABLE         │    │ ✓ Execute DDL            │
│   - ALTER_TABLE_FK       │    │ ✓ Extract & Load Data    │
│                          │    │ ✓ Apply Deferred FKs     │
│ ✓ schema_metadata{}      │ →  │ ✓ Validate Results       │
│   - Column definitions   │    │                          │
│   - Types & constraints  │    │ Output:                  │
│                          │    │ ✓ DataLoadingOutput     │
│ ✓ execution_order[]      │ →  │ ✓ Metrics & Statistics  │
│   - Table load order     │    │ ✓ Error/Success status  │
│                          │    │                          │
│ ✓ circular_dependencies[]│ →  │ ✓ Handle deferred FKs   │
│   - Tables with deferred │    │   after data load        │
│     FK constraints       │    │                          │
└──────────────────────────┘    └──────────────────────────┘
```

## Critical Concepts

### Execution Order (Why It Matters)

```
Table A (no FKs)          Execution Order: 1
  ↓
Table B (FK → A)          Execution Order: 2
  ↓
Table C (FK → B)          Execution Order: 3
  ↓
Table D (FK → B, C)       Execution Order: 4

⚠️  MUST load in this order to avoid constraint violations!
    execution_order = ['A', 'B', 'C', 'D']
```

### Circular Dependencies

```
Table X ↔ Table Y         (X.fk_y references Y.id)
                          (Y.fk_x references X.id)

Cannot create both FKs during CREATE TABLE!

Solution:
1. Create tables WITHOUT FKs: CREATE TABLE X, Y
2. Load all data from X and Y
3. Add FK constraints after: ALTER TABLE X ADD CONSTRAINT ...

circular_dependencies = ['X.fk_y', 'Y.fk_x']
→ Find corresponding ALTER TABLE statements
→ Execute after data load completes
```

## File I/O

```
Input Files
├── Source Database (via connection URL)
└── canonical_form/rules/
    ├── source_mappings/{db_type}.yaml
    └── target_mappings/{db_type}.yaml

Output Files
└── migration_output.json
    └── Can be loaded and passed to Phase 2
```

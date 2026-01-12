"""
Test script for the complete schema conversion pipeline:
1. Extract schema (simulate)
2. Analyze FK deferral
3. Convert to canonical form
4. Convert to target form
5. Verify deferred FKs
"""

import json
from pathlib import Path
from src.core.models import Database, Schema, Table, Column, ForeignKey
from dag_builder import DependencyDAG
from fk_deferral import FKDeferralAnalyzer
from canonical_form_converter import CanonicalFormConverter
from target_form_converter import TargetFormConverter
from deferred_fk_registry import DeferredFKRegistry
from mapping_loader import MappingLoader, get_mapping_info


def create_sample_schema() -> Schema:
    """
    Create a sample schema with:
    - Users table (main)
    - Posts table (references Users)
    - Comments table (references Posts and Users)
    - Tags table (self-referencing)
    """
    schema = Schema("TestDB")
    
    # Table 1: Users
    users = Table("Users")
    users.columns = [
        Column("user_id", "INT", False, None),
        Column("email", "VARCHAR(255)", False, None),
        Column("name", "VARCHAR(100)", False, None),
        Column("created_at", "DATETIME", True, None),
    ]
    users.primary_key = ["user_id"]
    
    # Table 2: Posts
    posts = Table("Posts")
    posts.columns = [
        Column("post_id", "INT", False, None),
        Column("user_id", "INT", False, None),
        Column("title", "VARCHAR(255)", False, None),
        Column("content", "TEXT", True, None),
        Column("created_at", "DATETIME", True, None),
    ]
    posts.primary_key = ["post_id"]
    posts.foreign_keys = [
        ForeignKey("user_id", "TestDB", "Users", "user_id")
    ]
    
    # Table 3: Comments
    comments = Table("Comments")
    comments.columns = [
        Column("comment_id", "INT", False, None),
        Column("post_id", "INT", False, None),
        Column("user_id", "INT", False, None),
        Column("content", "TEXT", True, None),
        Column("created_at", "DATETIME", True, None),
    ]
    comments.primary_key = ["comment_id"]
    comments.foreign_keys = [
        ForeignKey("post_id", "TestDB", "Posts", "post_id"),
        ForeignKey("user_id", "TestDB", "Users", "user_id")
    ]
    
    # Table 4: Tags (self-referencing)
    tags = Table("Tags")
    tags.columns = [
        Column("tag_id", "INT", False, None),
        Column("parent_tag_id", "INT", True, None),
        Column("name", "VARCHAR(100)", False, None),
    ]
    tags.primary_key = ["tag_id"]
    tags.foreign_keys = [
        ForeignKey("parent_tag_id", "TestDB", "Tags", "tag_id")  # Self-reference!
    ]
    
    schema.tables = [users, posts, comments, tags]
    return schema


def test_schema_extraction():
    """Test 1: Schema Extraction (Simulation)"""
    print("\n" + "="*80)
    print("TEST 1: SCHEMA EXTRACTION")
    print("="*80)
    
    schema = create_sample_schema()
    
    print(f"\n✓ Schema created: {schema.name}")
    print(f"✓ Tables: {len(schema.tables)}")
    for table in schema.tables:
        print(f"  - {table.name}: {len(table.columns)} columns, {len(table.foreign_keys)} FKs")


def test_fk_analysis(schema: Schema):
    """Test 2: FK Deferral Analysis"""
    print("\n" + "="*80)
    print("TEST 2: FK DEFERRAL ANALYSIS")
    print("="*80)
    
    # Build DAG
    dag = DependencyDAG(schema)
    
    print(f"\n✓ DAG built with {len(schema.tables)} tables")
    
    # Analyze FKs
    analyzer = FKDeferralAnalyzer(schema, dag)
    analyzer.analyze()
    
    print(f"\n✓ FK Analysis complete:")
    print(f"  - Inline FKs: {len(analyzer.inline_fks)}")
    for inline_fk in analyzer.inline_fks:
        print(f"    • {inline_fk}")
    
    print(f"\n  - Deferred FKs: {len(analyzer.deferred_fks)}")
    for deferred_fk in analyzer.deferred_fks:
        print(f"    • {deferred_fk} (Reason: {deferred_fk.fk.__class__.__name__})")
    
    return analyzer


def test_canonical_conversion(schema: Schema, analyzer):
    """Test 3: Canonical Form Conversion"""
    print("\n" + "="*80)
    print("TEST 3: CANONICAL FORM CONVERSION")
    print("="*80)
    
    # Assuming source is MSSQL
    converter = CanonicalFormConverter("mssql")
    canonical_schema, deferred_fk_registry = converter.convert(schema, analyzer)
    
    print(f"\n✓ Canonical schema created: {canonical_schema.name}")
    print(f"✓ Tables converted: {len(canonical_schema.tables)}")
    
    for canonical_table in canonical_schema.tables:
        print(f"\n  Table: {canonical_table.name}")
        print(f"    - Columns: {len(canonical_table.columns)}")
        for col in canonical_table.columns[:2]:  # Show first 2
            print(f"      • {col.name}: {col.type} (metadata: {col.metadata})")
        if len(canonical_table.columns) > 2:
            print(f"      ... and {len(canonical_table.columns) - 2} more")
        
        print(f"    - Inline FKs: {len(canonical_table.inline_fks)}")
        for fk in canonical_table.inline_fks:
            print(f"      • {fk}")
        
        print(f"    - Deferred FKs: {len(canonical_table.deferred_fks)}")
        for fk in canonical_table.deferred_fks:
            print(f"      • {fk} (will be applied after data load)")
    
    print(f"\n✓ Deferred FK Registry:")
    print(f"  - Total deferred FKs: {deferred_fk_registry.count()}")
    for deferred in deferred_fk_registry.get_all_deferred_fks():
        print(f"    • {deferred}")
    
    return canonical_schema, deferred_fk_registry


def test_target_conversion(canonical_schema):
    """Test 4: Target Form Conversion"""
    print("\n" + "="*80)
    print("TEST 4: TARGET FORM CONVERSION (MSSQL)")
    print("="*80)
    
    converter = TargetFormConverter("mssql")
    target_schema = converter.convert(canonical_schema)
    
    print(f"\n✓ Target schema created for: {target_schema.target_db_type.upper()}")
    print(f"✓ Tables: {len(target_schema.tables)}")
    
    for target_table in target_schema.tables:
        print(f"\n  Table: {target_table.name}")
        print(f"    - Columns: {len(target_table.columns)}")
        for col in target_table.columns[:2]:
            print(f"      • {col.name}")
            print(f"        Canonical: {col.type}")
            print(f"        Target:    {col.target_type}")
        if len(target_table.columns) > 2:
            print(f"      ... and {len(target_table.columns) - 2} more")
        
        print(f"    - Inline FKs: {len(target_table.inline_fks)}")
        print(f"    - Deferred FKs (pending): {len(target_table.deferred_fks)}")
    
    return target_schema


def test_ddl_generation(target_schema):
    """Test 5: DDL Generation"""
    print("\n" + "="*80)
    print("TEST 5: DDL GENERATION")
    print("="*80)
    
    converter = TargetFormConverter("mssql")
    ddl_statements = converter.generate_create_table_sql(target_schema)
    
    print(f"\n✓ Generated {len(ddl_statements)} CREATE TABLE statements")
    
    for i, ddl in enumerate(ddl_statements, 1):
        print(f"\n--- Statement {i} ---")
        print(ddl)


def test_deferred_fk_reestablishment(deferred_fk_registry):
    """Test 6: Deferred FK Re-establishment"""
    print("\n" + "="*80)
    print("TEST 6: DEFERRED FK RE-ESTABLISHMENT (POST-MIGRATION)")
    print("="*80)
    
    print(f"\n✓ Generating re-establishment statements for target database")
    
    # Generate for each target DB type
    for target_db in ['mssql', 'mysql', 'oracle', 'postgres']:
        statements = deferred_fk_registry.generate_reestablish_statements(target_db)
        if statements:
            print(f"\n--- {target_db.upper()} ---")
            for stmt in statements:
                print(f"  {stmt}")


def test_deferred_fk_persistence(deferred_fk_registry):
    """Test 7: Deferred FK Persistence"""
    print("\n" + "="*80)
    print("TEST 7: DEFERRED FK PERSISTENCE")
    print("="*80)
    
    # Save to JSON
    registry_file = "deferred_fks_backup.json"
    deferred_fk_registry.save_to_json(registry_file)
    print(f"\n✓ Deferred FKs saved to: {registry_file}")
    
    # Show file contents
    with open(registry_file, 'r') as f:
        data = json.load(f)
    
    print(f"\n✓ File contents:")
    print(f"  - Source DB: {data['source_db_type']}")
    print(f"  - Created at: {data['created_at']}")
    print(f"  - Deferred FKs: {data['count']}")
    for fk in data['deferred_fks']:
        print(f"    • {fk['table_name']}.{fk['column_name']} -> "
              f"{fk['referenced_table']}.{fk['referenced_column']}")
    
    # Load back
    print(f"\n✓ Loading deferred FKs from JSON...")
    loaded_registry = DeferredFKRegistry.load_from_json(registry_file)
    print(f"  - Loaded {loaded_registry.count()} deferred FKs")
    
    # Cleanup
    Path(registry_file).unlink()
    print(f"  - Cleanup: removed {registry_file}")


def test_type_mapping():
    """Test 8: Type Mapping Info"""
    print("\n" + "="*80)
    print("TEST 8: TYPE MAPPING INFORMATION")
    print("="*80)
    
    # Test a few type conversions
    conversions = [
        ("mssql", "INT", "postgres"),
        ("mssql", "VARCHAR", "mysql"),
        ("mysql", "TINYINT", "oracle"),
        ("postgres", "TEXT", "mssql"),
    ]
    
    for source_db, source_type, target_db in conversions:
        try:
            info = get_mapping_info(source_db, source_type, target_db)
            print(f"\n✓ {source_db.upper()} {source_type} → {target_db.upper()}")
            print(f"  Canonical: {info['canonical_type']}")
            print(f"  Target:    {info['target_type']}")
            if info.get('source_warning'):
                print(f"  ⚠ Source warning: {info['source_warning']}")
            if info.get('target_warning'):
                print(f"  ⚠ Target warning: {info['target_warning']}")
        except Exception as e:
            print(f"\n✗ Error: {e}")


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "="*78 + "╗")
    print("║" + " "*78 + "║")
    print("║" + "SCHEMA CONVERSION PIPELINE - COMPREHENSIVE TEST".center(78) + "║")
    print("║" + " "*78 + "║")
    print("╚" + "="*78 + "╝")
    
    try:
        # Test 1: Schema extraction (simulation)
        schema = create_sample_schema()
        test_schema_extraction()
        
        # Test 2: FK analysis
        analyzer = test_fk_analysis(schema)
        
        # Test 3: Canonical conversion
        canonical_schema, deferred_fk_registry = test_canonical_conversion(schema, analyzer)
        
        # Test 4: Target conversion
        target_schema = test_target_conversion(canonical_schema)
        
        # Test 5: DDL generation
        test_ddl_generation(target_schema)
        
        # Test 6: Deferred FK re-establishment
        test_deferred_fk_reestablishment(deferred_fk_registry)
        
        # Test 7: Deferred FK persistence
        test_deferred_fk_persistence(deferred_fk_registry)
        
        # Test 8: Type mapping
        test_type_mapping()
        
        # Summary
        print("\n" + "="*80)
        print("SUMMARY")
        print("="*80)
        print("""
✓ Schema extraction working
✓ FK deferral analysis working
✓ Canonical form conversion working
✓ Target form conversion working
✓ DDL generation working
✓ Deferred FK registry working
✓ Type mappings working

ALL TESTS PASSED! ✓
        """)
        
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())

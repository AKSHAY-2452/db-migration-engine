"""
Test script for database-specific DDL generation.
Tests CREATE TABLE statement generation for MSSQL, MySQL, PostgreSQL, and Oracle.
"""

from src.core.models import Database, Schema, Table, Column, ForeignKey
from canonical_form_converter import CanonicalFormConverter, CanonicalSchema, CanonicalTable, CanonicalColumn
from target_form_converter import TargetFormConverter, TargetTable, TargetColumn
from deferred_fk_registry import DeferredFKRegistry


def create_sample_canonical_schema() -> CanonicalSchema:
    """
    Create a sample canonical schema for testing
    """
    schema = CanonicalSchema("TestDB")
    
    # Table 1: Users
    users = CanonicalTable("users")
    users.columns = [
        CanonicalColumn("user_id", "BIG_INTEGER", False, None),
        CanonicalColumn("email", "STRING", False, None, {"length": 255}),
        CanonicalColumn("age", "SMALL_INTEGER", True, None),
        CanonicalColumn("is_active", "BOOLEAN", False, "true"),
        CanonicalColumn("balance", "DECIMAL", True, "0.00", {"precision": 10, "scale": 2}),
        CanonicalColumn("created_at", "DATETIME", False, "CURRENT_TIMESTAMP"),
    ]
    users.primary_key = ["user_id"]
    schema.tables.append(users)
    
    # Table 2: Orders with FK to Users
    orders = CanonicalTable("orders")
    orders.columns = [
        CanonicalColumn("order_id", "BIG_INTEGER", False, None),
        CanonicalColumn("user_id", "BIG_INTEGER", False, None),
        CanonicalColumn("order_total", "DECIMAL", False, None, {"precision": 12, "scale": 2}),
        CanonicalColumn("order_date", "DATE", False, "CURRENT_DATE"),
        CanonicalColumn("notes", "STRING", True, None, {"length": 1000}),
    ]
    orders.primary_key = ["order_id"]
    
    # Add inline FK
    fk = ForeignKey("user_id", "TestDB", "users", "user_id")
    orders.inline_fks = [fk]
    orders.foreign_keys = [fk]
    
    schema.tables.append(orders)
    
    return schema


def test_mssql_ddl_generation():
    """Test MSSQL-specific DDL generation"""
    print("\n" + "="*80)
    print("TEST: MSSQL DDL GENERATION")
    print("="*80)
    
    canonical_schema = create_sample_canonical_schema()
    
    # Convert to MSSQL target form
    converter = TargetFormConverter("mssql")
    target_schema = converter.convert(canonical_schema)
    
    # Generate DDL
    ddl_statements = converter.generate_create_table_sql(target_schema)
    
    print("\n✓ Generated MSSQL CREATE TABLE statements:")
    for i, ddl in enumerate(ddl_statements, 1):
        print(f"\n--- Table {i} ---")
        print(ddl)
    
    # Verify MSSQL-specific features
    mssql_ddl = ddl_statements[0]
    assert "[users]" in mssql_ddl, "MSSQL: Table should use square bracket quoting"
    assert "[user_id]" in mssql_ddl, "MSSQL: Columns should use square bracket quoting"
    assert "NVARCHAR" in mssql_ddl, "MSSQL: STRING type should be NVARCHAR"
    assert "BIT" in mssql_ddl, "MSSQL: BOOLEAN should be BIT"
    assert "DATETIME2" in mssql_ddl, "MSSQL: DATETIME should be DATETIME2"
    
    print("\n✓ MSSQL DDL validation passed!")


def test_mysql_ddl_generation():
    """Test MySQL-specific DDL generation"""
    print("\n" + "="*80)
    print("TEST: MYSQL DDL GENERATION")
    print("="*80)
    
    canonical_schema = create_sample_canonical_schema()
    
    # Convert to MySQL target form
    converter = TargetFormConverter("mysql")
    target_schema = converter.convert(canonical_schema)
    
    # Generate DDL
    ddl_statements = converter.generate_create_table_sql(target_schema)
    
    print("\n✓ Generated MySQL CREATE TABLE statements:")
    for i, ddl in enumerate(ddl_statements, 1):
        print(f"\n--- Table {i} ---")
        print(ddl)
    
    # Verify MySQL-specific features
    mysql_ddl = ddl_statements[0]
    assert "`users`" in mysql_ddl, "MySQL: Table should use backtick quoting"
    assert "`user_id`" in mysql_ddl, "MySQL: Columns should use backtick quoting"
    assert "VARCHAR" in mysql_ddl, "MySQL: STRING type should be VARCHAR"
    assert "TINYINT(1)" in mysql_ddl, "MySQL: BOOLEAN should be TINYINT(1)"
    assert "DATETIME" in mysql_ddl, "MySQL: DATETIME should be DATETIME"
    assert "ENGINE=InnoDB" in mysql_ddl, "MySQL: Should specify InnoDB engine"
    assert "utf8mb4_unicode_ci" in mysql_ddl, "MySQL: Should specify charset/collation"
    
    print("\n✓ MySQL DDL validation passed!")


def test_postgres_ddl_generation():
    """Test PostgreSQL-specific DDL generation"""
    print("\n" + "="*80)
    print("TEST: POSTGRESQL DDL GENERATION")
    print("="*80)
    
    canonical_schema = create_sample_canonical_schema()
    
    # Convert to PostgreSQL target form
    converter = TargetFormConverter("postgres")
    target_schema = converter.convert(canonical_schema)
    
    # Generate DDL
    ddl_statements = converter.generate_create_table_sql(target_schema)
    
    print("\n✓ Generated PostgreSQL CREATE TABLE statements:")
    for i, ddl in enumerate(ddl_statements, 1):
        print(f"\n--- Table {i} ---")
        print(ddl)
    
    # Verify PostgreSQL-specific features
    postgres_ddl = ddl_statements[0]
    assert '"users"' in postgres_ddl, "PostgreSQL: Table should use double-quote quoting"
    assert '"user_id"' in postgres_ddl, "PostgreSQL: Columns should use double-quote quoting"
    assert "VARCHAR" in postgres_ddl, "PostgreSQL: STRING type should be VARCHAR"
    assert "BOOLEAN" in postgres_ddl, "PostgreSQL: BOOLEAN should be BOOLEAN"
    assert "TIMESTAMP WITHOUT TIME ZONE" in postgres_ddl, "PostgreSQL: DATETIME should be TIMESTAMP"
    
    print("\n✓ PostgreSQL DDL validation passed!")


def test_oracle_ddl_generation():
    """Test Oracle-specific DDL generation"""
    print("\n" + "="*80)
    print("TEST: ORACLE DDL GENERATION")
    print("="*80)
    
    canonical_schema = create_sample_canonical_schema()
    
    # Convert to Oracle target form
    converter = TargetFormConverter("oracle")
    target_schema = converter.convert(canonical_schema)
    
    # Generate DDL
    ddl_statements = converter.generate_create_table_sql(target_schema)
    
    print("\n✓ Generated Oracle CREATE TABLE statements:")
    for i, ddl in enumerate(ddl_statements, 1):
        print(f"\n--- Table {i} ---")
        print(ddl)
    
    # Verify Oracle-specific features
    oracle_ddl = ddl_statements[0]
    assert "USERS" in oracle_ddl, "Oracle: Table should be uppercase (unquoted)"
    assert "USER_ID" in oracle_ddl, "Oracle: Columns should be uppercase"
    assert "VARCHAR2" in oracle_ddl, "Oracle: STRING type should be VARCHAR2"
    assert "NUMBER(1)" in oracle_ddl, "Oracle: BOOLEAN should be NUMBER(1)"
    assert "DATE" in oracle_ddl, "Oracle: DATETIME should be DATE"
    
    print("\n✓ Oracle DDL validation passed!")


def test_deferred_fk_generation():
    """Test database-specific deferred FK generation"""
    print("\n" + "="*80)
    print("TEST: DEFERRED FK GENERATION (Multiple Databases)")
    print("="*80)
    
    # Create registry with deferred FKs
    registry = DeferredFKRegistry("postgres")
    registry.add_deferred_fk(
        table_name="posts",
        column_name="author_id",
        referenced_table="users",
        referenced_schema="public",
        referenced_column="user_id",
        reason="circular_cycle"
    )
    
    # Generate for each database
    for target_db in ['mssql', 'mysql', 'postgres', 'oracle']:
        print(f"\n--- {target_db.upper()} ---")
        statements = registry.generate_reestablish_statements(target_db)
        for stmt in statements:
            print(f"  {stmt}")
        
        # Verify database-specific syntax
        if target_db == 'mssql':
            assert any('[' in s for s in statements), f"{target_db}: Should use square brackets"
        elif target_db == 'mysql':
            assert any('`' in s for s in statements), f"{target_db}: Should use backticks"
        elif target_db == 'postgres':
            assert any('"' in s for s in statements), f"{target_db}: Should use double quotes"
        elif target_db == 'oracle':
            assert any(s.isupper() for s in statements[0].split()), f"{target_db}: Should have uppercase identifiers"
    
    print("\n✓ Deferred FK generation validation passed!")


def test_identifier_quoting():
    """Test identifier quoting for each database"""
    print("\n" + "="*80)
    print("TEST: IDENTIFIER QUOTING")
    print("="*80)
    
    test_cases = [
        ("mssql", "[table_name]", "[column_name]"),
        ("mysql", "`table_name`", "`column_name`"),
        ("postgres", '"table_name"', '"column_name"'),
        ("oracle", "TABLE_NAME", "COLUMN_NAME"),  # uppercase, no quotes
    ]
    
    for db_type, expected_table, expected_col in test_cases:
        converter = TargetFormConverter(db_type)
        quoted_table = converter.quote_identifier("table_name")
        quoted_col = converter.quote_identifier("column_name")
        
        print(f"\n{db_type.upper()}:")
        print(f"  Table:  {quoted_table} (expected: {expected_table})")
        print(f"  Column: {quoted_col} (expected: {expected_col})")
        
        assert quoted_table == expected_table, f"{db_type}: Table quoting mismatch"
        assert quoted_col == expected_col, f"{db_type}: Column quoting mismatch"
    
    print("\n✓ Identifier quoting validation passed!")


def test_auto_increment_syntax():
    """Test auto-increment syntax for each database"""
    print("\n" + "="*80)
    print("TEST: AUTO-INCREMENT SYNTAX")
    print("="*80)
    
    for db_type in ['mssql', 'mysql', 'postgres', 'oracle']:
        converter = TargetFormConverter(db_type)
        syntax = converter.get_auto_increment_syntax("id", start_value=1000)
        
        print(f"\n{db_type.upper()}:")
        print(f"  {syntax}")
        
        # Verify database-specific patterns
        if db_type == 'mssql':
            assert 'IDENTITY' in syntax, f"{db_type}: Should use IDENTITY"
            assert '[' in syntax, f"{db_type}: Should quote with brackets"
        elif db_type == 'mysql':
            assert 'AUTO_INCREMENT' in syntax, f"{db_type}: Should use AUTO_INCREMENT"
            assert '`' in syntax, f"{db_type}: Should quote with backticks"
        elif db_type == 'postgres':
            assert 'BIGSERIAL' in syntax, f"{db_type}: Should use BIGSERIAL"
        elif db_type == 'oracle':
            assert 'GENERATED ALWAYS AS IDENTITY' in syntax, f"{db_type}: Should use GENERATED ALWAYS AS IDENTITY"
    
    print("\n✓ Auto-increment syntax validation passed!")


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "="*78 + "╗")
    print("║" + " "*78 + "║")
    print("║" + "DATABASE-SPECIFIC DDL GENERATION TEST SUITE".center(78) + "║")
    print("║" + " "*78 + "║")
    print("╚" + "="*78 + "╝")
    
    try:
        test_mssql_ddl_generation()
        test_mysql_ddl_generation()
        test_postgres_ddl_generation()
        test_oracle_ddl_generation()
        test_deferred_fk_generation()
        test_identifier_quoting()
        test_auto_increment_syntax()
        
        print("\n" + "="*80)
        print("SUMMARY")
        print("="*80)
        print("""
✓ MSSQL DDL generation working
✓ MySQL DDL generation working
✓ PostgreSQL DDL generation working
✓ Oracle DDL generation working
✓ Deferred FK generation working
✓ Identifier quoting working
✓ Auto-increment syntax working

ALL TESTS PASSED! ✓
        """)
        
    except AssertionError as e:
        print(f"\n✗ ASSERTION FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())

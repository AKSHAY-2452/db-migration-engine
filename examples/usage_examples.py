"""
Example: Using the Database Migration Pipeline

This example demonstrates how to use the unified pipeline to migrate
a PostgreSQL schema to MySQL.
"""

from src.pipeline.migration_pipeline import (
    MigrationPipeline,
    PipelineInput,
    DatabaseType,
)


def example_basic_usage():
    """Basic example of using the migration pipeline"""
    
    # Initialize the pipeline
    pipeline = MigrationPipeline()
    
    # Configure the migration
    input_config = PipelineInput(
        source_connection_url="postgresql://user:password@localhost:5432/mydb",
        source_db_type=DatabaseType.POSTGRES,
        target_db_type=DatabaseType.MYSQL,
    )
    
    # Execute the migration
    output = pipeline.execute(input_config)
    
    # Check for errors
    if output.errors:
        print("Migration errors:")
        for error in output.errors:
            print(f"  - {error}")
        return
    
    # Print summary
    print(f"Migrated {output.schema_count} schemas with {output.table_count} tables")
    print(f"Generated {len(output.ddl_statements)} DDL statements")
    
    # Print execution order
    print("\nTable execution order (for data loading):")
    for i, table in enumerate(output.execution_order, 1):
        print(f"  {i}. {table}")
    
    # Print circular dependencies (if any)
    if output.circular_dependencies:
        print("\nCircular dependencies (FKs will be deferred):")
        for dep in output.circular_dependencies:
            print(f"  - {dep}")
    
    # Save output for data loading phase
    output.to_json("migration_output.json")
    print("\nOutput saved to migration_output.json")


def example_with_schema_filter():
    """Example with schema and table filtering"""
    
    pipeline = MigrationPipeline()
    
    input_config = PipelineInput(
        source_connection_url="postgresql://user:password@localhost:5432/mydb",
        source_db_type=DatabaseType.POSTGRES,
        target_db_type=DatabaseType.MSSQL,
        schema_filter=["public", "analytics"],  # Only these schemas
        table_filter=["users", "orders", "products"],  # Only these tables
    )
    
    output = pipeline.execute(input_config)
    return output


def example_inspect_ddl():
    """Example: Inspect generated DDL statements"""
    
    pipeline = MigrationPipeline()
    
    input_config = PipelineInput(
        source_connection_url="postgresql://user:password@localhost:5432/mydb",
        source_db_type=DatabaseType.POSTGRES,
        target_db_type=DatabaseType.MYSQL,
    )
    
    output = pipeline.execute(input_config)
    
    # Print all CREATE TABLE statements
    print("CREATE TABLE Statements:")
    print("=" * 80)
    for stmt in output.ddl_statements:
        if stmt.statement_type == 'CREATE_TABLE':
            print(f"\n{stmt.schema}.{stmt.table}:")
            print(stmt.statement)
    
    # Print all ALTER TABLE statements (deferred FKs)
    if any(s.statement_type == 'ALTER_TABLE_FK' for s in output.ddl_statements):
        print("\n\nDEFERRED FOREIGN KEY Statements:")
        print("=" * 80)
        for stmt in output.ddl_statements:
            if stmt.statement_type == 'ALTER_TABLE_FK':
                print(f"\n{stmt.statement}")


def example_inspect_schema_metadata():
    """Example: Inspect schema structure metadata"""
    
    pipeline = MigrationPipeline()
    
    input_config = PipelineInput(
        source_connection_url="postgresql://user:password@localhost:5432/mydb",
        source_db_type=DatabaseType.POSTGRES,
        target_db_type=DatabaseType.MYSQL,
    )
    
    output = pipeline.execute(input_config)
    
    # Inspect schema metadata
    for schema_name, schema_info in output.schema_metadata.items():
        print(f"\nSchema: {schema_name}")
        for table_info in schema_info['tables']:
            print(f"  Table: {table_info['name']}")
            
            # Print columns
            for col in table_info['columns']:
                nullable = "NULL" if col['nullable'] else "NOT NULL"
                print(f"    - {col['name']}: {col['type']} {nullable}")
            
            # Print primary key
            if table_info['primary_key']:
                pk = ', '.join(table_info['primary_key'])
                print(f"    Primary Key: {pk}")
            
            # Print foreign keys
            if table_info['foreign_keys']:
                for fk in table_info['foreign_keys']:
                    print(f"    Foreign Key: {fk['column']} -> {fk['references']}")


def example_load_saved_output():
    """Example: Load previously generated output and inspect it"""
    
    from src.pipeline.migration_pipeline import PipelineOutput
    
    # Load output from a saved JSON file
    output = PipelineOutput.from_json("migration_output.json")
    
    print(f"Source DB: {output.source_db_type}")
    print(f"Target DB: {output.target_db_type}")
    print(f"Schemas: {output.schema_count}")
    print(f"Tables: {output.table_count}")
    print(f"DDL Statements: {len(output.ddl_statements)}")
    
    # Use this output in your data loading pipeline
    # See docs/DATA_LOADING_GUIDE.md for details


if __name__ == "__main__":
    print("Example 1: Basic Usage")
    print("=" * 80)
    example_basic_usage()
    
    print("\n\nExample 2: Inspect Generated DDL")
    print("=" * 80)
    # example_inspect_ddl()
    
    print("\n\nExample 3: Inspect Schema Metadata")
    print("=" * 80)
    # example_inspect_schema_metadata()

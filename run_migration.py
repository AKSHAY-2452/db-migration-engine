#!/usr/bin/env python3
"""
Main entry point for the DB Migration Engine

Usage:
    python run_migration.py --source postgresql://user:pass@localhost/db \
                            --source-type postgres \
                            --target mysql://user:pass@localhost/db \
                            --target-type mysql \
                            --output migration_output.json

For data loading:
    1. Run this script to generate migration_output.json
    2. Pass the output to your data loading implementation
    3. Data loading will use execution_order and schema_metadata
"""

import argparse
import json
import sys
from pathlib import Path

from src.pipeline.migration_pipeline import (
    MigrationPipeline,
    PipelineInput,
    DatabaseType,
)


def main():
    parser = argparse.ArgumentParser(
        description="Database Schema Migration Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # PostgreSQL to MySQL migration
  python run_migration.py \\
    --source postgresql://user:pass@localhost/source_db \\
    --source-type postgres \\
    --target-type mysql \\
    --output migration_output.json

  # With schema filtering
  python run_migration.py \\
    --source postgresql://user:pass@localhost/source_db \\
    --source-type postgres \\
    --target-type mssql \\
    --schemas public,analytics \\
    --output migration_output.json

  # Oracle to PostgreSQL
  python run_migration.py \\
    --source oracle://user:pass@localhost:1521/orcl \\
    --source-type oracle \\
    --target-type postgres \\
    --rules canonical_form/rules \\
    --output migration_output.json
        """,
    )

    parser.add_argument(
        "--source",
        required=True,
        help="Source database connection URL (e.g., postgresql://user:pass@host/db)",
    )

    parser.add_argument(
        "--source-type",
        required=True,
        choices=["postgres", "mysql", "mssql", "oracle"],
        help="Source database type",
    )

    parser.add_argument(
        "--target-type",
        required=True,
        choices=["postgres", "mysql", "mssql", "oracle"],
        help="Target database type",
    )

    parser.add_argument(
        "--schemas",
        help="Comma-separated list of schemas to migrate (e.g., public,analytics)",
    )

    parser.add_argument(
        "--tables",
        help="Comma-separated list of tables to migrate (e.g., users,orders,products)",
    )

    parser.add_argument(
        "--rules",
        default="canonical_form/rules",
        help="Path to canonical_form/rules directory (default: canonical_form/rules)",
    )

    parser.add_argument(
        "--output",
        default="migration_output.json",
        help="Output file path for migration results (default: migration_output.json)",
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose output",
    )

    args = parser.parse_args()

    # Validate output path
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Parse optional filters
    schema_filter = None
    if args.schemas:
        schema_filter = [s.strip() for s in args.schemas.split(",")]

    table_filter = None
    if args.tables:
        table_filter = [t.strip() for t in args.tables.split(",")]

    # Create input configuration
    try:
        input_config = PipelineInput(
            source_connection_url=args.source,
            source_db_type=DatabaseType(args.source_type),
            target_db_type=DatabaseType(args.target_type),
            rules_path=args.rules if Path(args.rules).exists() else None,
            schema_filter=schema_filter,
            table_filter=table_filter,
        )
    except ValueError as e:
        print(f"Error: Invalid configuration - {e}", file=sys.stderr)
        return 1

    # Execute pipeline
    print(f"Starting migration pipeline...")
    print(f"  Source: {args.source_type}")
    print(f"  Target: {args.target_type}")
    if schema_filter:
        print(f"  Schemas: {', '.join(schema_filter)}")
    if table_filter:
        print(f"  Tables: {', '.join(table_filter)}")
    print()

    try:
        pipeline = MigrationPipeline(rules_path=args.rules)
        output = pipeline.execute(input_config)

        # Check for errors
        if output.errors:
            print("ERRORS ENCOUNTERED:", file=sys.stderr)
            for error in output.errors:
                print(f"  - {error}", file=sys.stderr)
            return 1

        # Print summary
        print(f"✓ Migration completed successfully")
        print(f"  Schemas: {output.schema_count}")
        print(f"  Tables: {output.table_count}")
        print(f"  DDL Statements: {len(output.ddl_statements)}")

        if output.warnings:
            print(f"\nWARNINGS:")
            for warning in output.warnings:
                print(f"  - {warning}")

        if output.circular_dependencies:
            print(f"\nCircular dependencies found (FKs will be deferred):")
            for dep in output.circular_dependencies:
                print(f"  - {dep}")

        # Save output
        output.to_json(str(output_path))
        print(f"\n✓ Output saved to: {output_path}")

        if args.verbose:
            print(f"\nTable execution order for data loading:")
            for i, table in enumerate(output.execution_order, 1):
                print(f"  {i}. {table}")

        print(f"\nNext step: Use the output JSON in your data loading pipeline")
        print(f"See docs/DATA_LOADING_GUIDE.md for integration instructions")

        return 0

    except Exception as e:
        print(f"Error: Migration failed - {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

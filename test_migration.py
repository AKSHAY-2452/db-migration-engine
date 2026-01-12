#!/usr/bin/env python3
"""
Test script to verify the migration pipeline with Docker PostgreSQL container
"""

import json
import sys
from pathlib import Path

from src.pipeline.migration_pipeline import (
    MigrationPipeline,
    PipelineInput,
    DatabaseType,
)


def main():
    """Run migration test"""
    
    # Source: PostgreSQL (running in Docker)
    source_url = "postgresql://migration_user:migration_pass@localhost:5432/source_db"
    
    print("=" * 60)
    print("Database Migration Engine - Test Run")
    print("=" * 60)
    print(f"\nSource Database: PostgreSQL")
    print(f"Source URL: {source_url}")
    print(f"Target Type: MySQL")
    print("\n" + "=" * 60)
    
    # Initialize pipeline
    pipeline = MigrationPipeline()
    
    # Create pipeline input configuration
    input_config = PipelineInput(
        source_connection_url=source_url,
        source_db_type=DatabaseType.POSTGRES,
        target_db_type=DatabaseType.MYSQL,
    )
    
    try:
        print("\n[1/3] Extracting schema from source database...")
        output = pipeline.execute(input_config)
        print("✓ Schema extraction completed")
        
        print("\n[2/3] Generating DDL for target database (MySQL)...")
        print("\n" + "-" * 60)
        print("Generated DDL Statements:")
        print("-" * 60)
        
        # Display DDL statements
        for ddl in output.ddl_statements:
            print(f"\n{ddl}\n")
        
        print("-" * 60)
        print("✓ DDL generation completed")
        
        print("\n[3/3] Saving migration output...")
        output_path = "migration_output.json"
        output.to_json(output_path)
        print(f"✓ Output saved to {output_path}")
        
        print("\n" + "=" * 60)
        print("Migration Test Summary:")
        print("=" * 60)
        print(f"Tables Migrated: {len(output.schema_metadata.get('tables', []))}")
        print(f"Total DDL Statements: {len(output.ddl_statements)}")
        print(f"Execution Order: {output.execution_order}")
        print("\n✓ Test completed successfully!")
        print("=" * 60)
        
        return 0
        
    except Exception as e:
        print(f"\n✗ Error during migration: {str(e)}")
        print("\nTroubleshooting tips:")
        print("1. Ensure Docker container is running: docker-compose up -d")
        print("2. Wait for database to be healthy: docker-compose ps")
        print("3. Check database connectivity: psql -h localhost -U migration_user -d source_db")
        print(f"\nFull error:\n{e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

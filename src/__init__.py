"""DB Migration Engine - Database Schema and Data Migration Pipeline"""

__version__ = "1.0.0"
__author__ = "Database Migration Team"

from src.pipeline.migration_pipeline import (
    MigrationPipeline,
    PipelineInput,
    PipelineOutput,
    DDLStatement,
    DatabaseType,
)

__all__ = [
    "MigrationPipeline",
    "PipelineInput",
    "PipelineOutput",
    "DDLStatement",
    "DatabaseType",
]

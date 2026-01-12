"""
Database Schema Migration Pipeline

A unified, production-grade pipeline for migrating database schemas across different database systems.

Pipeline Flow:
    1. Schema Extraction      - Extract schema from source database
    2. Canonical Conversion   - Convert to database-agnostic canonical form
    3. Type Mapping           - Map canonical types to target database types
    4. Dependency Analysis    - Build table dependency graph (DAG)
    5. FK Deferral Analysis   - Handle circular dependencies
    6. DDL Generation         - Generate target database DDL statements

Input:  Source database connection URL (or connection config)
Output: Dictionary with target database DDL statements + metadata
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any
from pathlib import Path
import json
from enum import Enum

# Import core modules (these will be restructured into src/core)
from ..core.models import Database, Schema, Table, Column, ForeignKey
from ..core.extractor import SchemaExtractor
from ..core.canonical_form_converter import CanonicalFormConverter
from ..core.target_form_converter import TargetFormConverter
from ..core.dag_builder import DependencyDAG
from ..core.fk_deferral import FKDeferralAnalyzer
from ..core.fk_sql_generator import FKSQLGenerator
from ..utils.mapping_loader import MappingLoader


class DatabaseType(str, Enum):
    """Supported database types"""
    POSTGRES = "postgres"
    MYSQL = "mysql"
    MSSQL = "mssql"
    ORACLE = "oracle"


@dataclass
class PipelineInput:
    """
    Schema migration pipeline input contract.
    
    This is the input your colleague will extend when adding the data loading stage.
    """
    source_connection_url: str
    source_db_type: DatabaseType
    target_db_type: DatabaseType
    rules_path: Optional[str] = None
    schema_filter: Optional[List[str]] = None  # Only migrate specific schemas
    table_filter: Optional[List[str]] = None   # Only migrate specific tables
    
    def __post_init__(self):
        if isinstance(self.source_db_type, str):
            self.source_db_type = DatabaseType(self.source_db_type)
        if isinstance(self.target_db_type, str):
            self.target_db_type = DatabaseType(self.target_db_type)


@dataclass
class DDLStatement:
    """Single DDL statement with metadata"""
    statement_type: str  # 'CREATE_TABLE' or 'ALTER_TABLE_FK'
    database: str
    schema: str
    table: str
    statement: str
    execution_order: int = 0  # For ordering when executing
    dependencies: List[str] = field(default_factory=list)  # List of table names this depends on


@dataclass
class PipelineOutput:
    """
    Schema migration pipeline output contract.
    
    This is what your colleague receives and uses to load data.
    They will extend this with data loading results and statistics.
    """
    # Core DDL outputs
    ddl_statements: List[DDLStatement] = field(default_factory=list)
    
    # Metadata
    source_db_type: str = ""
    target_db_type: str = ""
    schema_count: int = 0
    table_count: int = 0
    
    # Schema structure (useful for reference)
    schema_metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Execution info
    execution_order: List[str] = field(default_factory=list)  # Table execution order
    circular_dependencies: List[str] = field(default_factory=list)
    
    # Errors and warnings
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        """Convert output to dictionary for serialization"""
        return {
            'ddl_statements': [asdict(stmt) for stmt in self.ddl_statements],
            'source_db_type': self.source_db_type,
            'target_db_type': self.target_db_type,
            'schema_count': self.schema_count,
            'table_count': self.table_count,
            'schema_metadata': self.schema_metadata,
            'execution_order': self.execution_order,
            'circular_dependencies': self.circular_dependencies,
            'errors': self.errors,
            'warnings': self.warnings,
        }
    
    def to_json(self, filepath: str) -> None:
        """Save output as JSON for data loading stage"""
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def from_json(cls, filepath: str) -> 'PipelineOutput':
        """Load output from JSON file"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        output = cls()
        output.source_db_type = data.get('source_db_type', '')
        output.target_db_type = data.get('target_db_type', '')
        output.schema_count = data.get('schema_count', 0)
        output.table_count = data.get('table_count', 0)
        output.schema_metadata = data.get('schema_metadata', {})
        output.execution_order = data.get('execution_order', [])
        output.circular_dependencies = data.get('circular_dependencies', [])
        output.errors = data.get('errors', [])
        output.warnings = data.get('warnings', [])
        
        output.ddl_statements = [
            DDLStatement(**stmt) for stmt in data.get('ddl_statements', [])
        ]
        
        return output


class MigrationPipeline:
    """
    Main pipeline orchestrator.
    
    Usage:
        pipeline = MigrationPipeline()
        input_config = PipelineInput(
            source_connection_url="postgresql://...",
            source_db_type=DatabaseType.POSTGRES,
            target_db_type=DatabaseType.MYSQL
        )
        output = pipeline.execute(input_config)
        output.to_json("migration_output.json")
    """
    
    def __init__(self, rules_path: Optional[str] = None):
        """
        Initialize pipeline with optional custom rules path.
        
        Args:
            rules_path: Path to canonical_form/rules directory
        """
        self.rules_path = rules_path
        self.mapping_loader = MappingLoader(rules_path)
        self.extractor = SchemaExtractor()
        self.output = None
    
    def execute(self, input_config: PipelineInput) -> PipelineOutput:
        """
        Execute the complete migration pipeline.
        
        Args:
            input_config: PipelineInput with source/target database info
            
        Returns:
            PipelineOutput with DDL statements and metadata
        """
        self.output = PipelineOutput(
            source_db_type=input_config.source_db_type.value,
            target_db_type=input_config.target_db_type.value,
        )
        
        try:
            # Step 1: Extract source schema
            database = self._step_extract_schema(input_config)
            
            # Step 2: Convert to canonical form
            canonical_db = self._step_canonical_conversion(
                database, 
                input_config.source_db_type
            )
            
            # Step 3: Analyze dependencies
            self._step_analyze_dependencies(canonical_db)
            
            # Step 4: Handle FK deferral
            deferred_fks = self._step_fk_deferral_analysis(canonical_db)
            
            # Step 5: Convert to target form
            target_db = self._step_target_conversion(
                canonical_db,
                input_config.target_db_type
            )
            
            # Step 6: Generate DDL statements
            self._step_generate_ddl(
                target_db,
                deferred_fks,
                input_config.target_db_type
            )
            
        except Exception as e:
            self.output.errors.append(f"Pipeline execution failed: {str(e)}")
            raise
        
        return self.output
    
    def _step_extract_schema(self, config: PipelineInput) -> Database:
        """Step 1: Extract schema from source database"""
        try:
            database = self.extractor.extract_schema(config.source_connection_url)
            
            # Apply filters if specified
            if config.schema_filter:
                database.schemas = [
                    s for s in database.schemas if s.name in config.schema_filter
                ]
            
            self.output.schema_count = len(database.schemas)
            self.output.table_count = sum(len(s.tables) for s in database.schemas)
            
            return database
        except Exception as e:
            self.output.errors.append(f"Schema extraction failed: {str(e)}")
            raise
    
    def _step_canonical_conversion(self, database: Database, source_type: DatabaseType) -> Database:
        """Step 2: Convert schema to canonical (database-agnostic) form"""
        try:
            converter = CanonicalFormConverter(
                rules_path=self.rules_path,
                source_db_type=source_type.value
            )
            canonical_db = converter.convert(database)
            return canonical_db
        except Exception as e:
            self.output.errors.append(f"Canonical conversion failed: {str(e)}")
            raise
    
    def _step_analyze_dependencies(self, database: Database) -> None:
        """Step 3: Analyze table dependencies"""
        try:
            for schema in database.schemas:
                dag = DependencyDAG(schema)
                
                if dag.has_cycle():
                    cycles = dag.find_cycles()
                    self.output.warnings.append(
                        f"Circular dependency detected in schema {schema.name}: {cycles}"
                    )
                
                # Store topological order for execution
                topo_order = dag.topological_sort()
                self.output.execution_order.extend(topo_order)
        
        except Exception as e:
            self.output.errors.append(f"Dependency analysis failed: {str(e)}")
            raise
    
    def _step_fk_deferral_analysis(self, database: Database) -> List:
        """Step 4: Analyze and defer circular foreign keys"""
        try:
            deferred_fks = []
            for schema in database.schemas:
                # Build DAG for this schema first (built in __init__)
                dag = DependencyDAG(schema)
                
                # Then analyze FK deferral
                analyzer = FKDeferralAnalyzer(schema, dag)
                inline_fks, deferred = analyzer.analyze()
                deferred_fks.extend(deferred)
                
                if deferred:
                    self.output.circular_dependencies.extend([
                        f"{d.table_name}.{d.fk.column}" for d in deferred
                    ])
            
            return deferred_fks
        except Exception as e:
            self.output.errors.append(f"FK deferral analysis failed: {str(e)}")
            raise
    
    def _step_target_conversion(self, database: Database, target_type: DatabaseType) -> Database:
        """Step 5: Convert canonical schema to target database types"""
        try:
            converter = TargetFormConverter(
                rules_path=self.rules_path,
                target_db_type=target_type.value
            )
            target_db = converter.convert(database)
            return target_db
        except Exception as e:
            self.output.errors.append(f"Target conversion failed: {str(e)}")
            raise
    
    def _step_generate_ddl(
        self, 
        database: Database, 
        deferred_fks: List, 
        target_type: DatabaseType
    ) -> None:
        """Step 6: Generate DDL statements for target database"""
        try:
            fk_generator = FKSQLGenerator()
            execution_idx = 0
            
            # Generate CREATE TABLE statements
            for schema in database.schemas:
                for table in schema.tables:
                    ddl = self._generate_create_table_ddl(table, schema.name, target_type)
                    
                    stmt = DDLStatement(
                        statement_type='CREATE_TABLE',
                        database=database.__class__.__name__,
                        schema=schema.name,
                        table=table.name,
                        statement=ddl,
                        execution_order=execution_idx,
                        dependencies=[]
                    )
                    self.output.ddl_statements.append(stmt)
                    execution_idx += 1
            
            # Generate deferred FK ALTER TABLE statements
            for deferred_fk in deferred_fks:
                fk_sql = fk_generator.generate_fk_sql(
                    deferred_fk,
                    target_type.value
                )
                
                stmt = DDLStatement(
                    statement_type='ALTER_TABLE_FK',
                    database=database.__class__.__name__,
                    schema=deferred_fk.schema_name,
                    table=deferred_fk.table_name,
                    statement=fk_sql,
                    execution_order=execution_idx,
                    dependencies=[deferred_fk.fk.referenced_table]
                )
                self.output.ddl_statements.append(stmt)
                execution_idx += 1
            
            # Store schema metadata for reference
            self._store_schema_metadata(database)
        
        except Exception as e:
            self.output.errors.append(f"DDL generation failed: {str(e)}")
            raise
    
    def _generate_create_table_ddl(self, table: Table, schema_name: str, target_type: DatabaseType) -> str:
        """Generate CREATE TABLE DDL for a specific table"""
        # This will be implemented based on target_type
        # For now, return a placeholder that will be implemented
        target = target_type.value
        
        if target == 'postgres':
            return self._postgres_create_table(table, schema_name)
        elif target == 'mysql':
            return self._mysql_create_table(table, schema_name)
        elif target == 'mssql':
            return self._mssql_create_table(table, schema_name)
        elif target == 'oracle':
            return self._oracle_create_table(table, schema_name)
        else:
            return self._postgres_create_table(table, schema_name)
    
    def _postgres_create_table(self, table: Table, schema_name: str) -> str:
        """Generate PostgreSQL CREATE TABLE statement"""
        lines = [f"CREATE TABLE IF NOT EXISTS {schema_name}.{table.name} ("]
        
        col_defs = []
        for col in table.columns:
            nullable = "NOT NULL" if not col.nullable else ""
            default = f"DEFAULT {col.default}" if col.default else ""
            col_def = f"    {col.name} {col.type} {nullable} {default}".strip()
            col_defs.append(col_def)
        
        if table.primary_key:
            pk_cols = ", ".join(table.primary_key)
            col_defs.append(f"    PRIMARY KEY ({pk_cols})")
        
        lines.append(",\n".join(col_defs))
        lines.append(");")
        
        return "\n".join(lines)
    
    def _mysql_create_table(self, table: Table, schema_name: str) -> str:
        """Generate MySQL CREATE TABLE statement"""
        lines = [f"CREATE TABLE IF NOT EXISTS `{schema_name}`.`{table.name}` ("]
        
        col_defs = []
        for col in table.columns:
            nullable = "NOT NULL" if not col.nullable else ""
            default = f"DEFAULT {col.default}" if col.default else ""
            col_def = f"    `{col.name}` {col.type} {nullable} {default}".strip()
            col_defs.append(col_def)
        
        if table.primary_key:
            pk_cols = "`, `".join(table.primary_key)
            col_defs.append(f"    PRIMARY KEY (`{pk_cols}`)")
        
        lines.append(",\n".join(col_defs))
        lines.append(");")
        
        return "\n".join(lines)
    
    def _mssql_create_table(self, table: Table, schema_name: str) -> str:
        """Generate SQL Server CREATE TABLE statement"""
        lines = [f"CREATE TABLE [{schema_name}].[{table.name}] ("]
        
        col_defs = []
        for col in table.columns:
            nullable = "NOT NULL" if not col.nullable else ""
            default = f"DEFAULT {col.default}" if col.default else ""
            col_def = f"    [{col.name}] {col.type} {nullable} {default}".strip()
            col_defs.append(col_def)
        
        if table.primary_key:
            pk_cols = "], [".join(table.primary_key)
            col_defs.append(f"    CONSTRAINT [pk_{table.name}] PRIMARY KEY ([{pk_cols}])")
        
        lines.append(",\n".join(col_defs))
        lines.append(");")
        
        return "\n".join(lines)
    
    def _oracle_create_table(self, table: Table, schema_name: str) -> str:
        """Generate Oracle CREATE TABLE statement"""
        lines = [f"CREATE TABLE {schema_name}.{table.name} ("]
        
        col_defs = []
        for col in table.columns:
            nullable = "NOT NULL" if not col.nullable else ""
            default = f"DEFAULT {col.default}" if col.default else ""
            col_def = f"    {col.name} {col.type} {nullable} {default}".strip()
            col_defs.append(col_def)
        
        if table.primary_key:
            pk_cols = ", ".join(table.primary_key)
            col_defs.append(f"    CONSTRAINT pk_{table.name} PRIMARY KEY ({pk_cols})")
        
        lines.append(",\n".join(col_defs))
        lines.append(");")
        
        return "\n".join(lines)
    
    def _store_schema_metadata(self, database: Database) -> None:
        """Store schema structure metadata for reference"""
        for schema in database.schemas:
            self.output.schema_metadata[schema.name] = {
                'tables': [
                    {
                        'name': table.name,
                        'columns': [
                            {
                                'name': col.name,
                                'type': str(col.type),
                                'nullable': col.nullable,
                            }
                            for col in table.columns
                        ],
                        'primary_key': table.primary_key,
                        'foreign_keys': [
                            {
                                'column': fk.column,
                                'references': f"{fk.referenced_schema}.{fk.referenced_table}.{fk.referenced_column}"
                            }
                            for fk in table.foreign_keys
                        ]
                    }
                    for table in schema.tables
                ]
            }

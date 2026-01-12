import yaml
from typing import Dict, List, Tuple, Any
from pathlib import Path
from .models import Table, Column, ForeignKey, Schema, Database
from .deferred_fk_registry import DeferredFKRegistry
from .fk_deferral import FKDeferralAnalyzer, DeferredFK


class TypeMappingLoader:
    """
    Loads type mapping YAML files from canonical_form/rules/source_mappings
    """
    
    def __init__(self, rules_base_path: str = None):
        """
        Args:
            rules_base_path: Path to canonical_form/rules directory
        """
        if rules_base_path is None:
            # Try to find it relative to this file
            current_dir = Path(__file__).parent.parent
            rules_base_path = current_dir / "canonical_form" / "rules"
        
        self.rules_path = Path(rules_base_path)
        self.source_mappings = {}
        self._load_mappings()
    
    def _load_mappings(self) -> None:
        """Load all source mapping files"""
        mappings_dir = self.rules_path / "source_mappings"
        
        for db_type in ['mssql', 'mysql', 'oracle', 'postgres']:
            mapping_file = mappings_dir / f"{db_type}.yaml"
            if mapping_file.exists():
                with open(mapping_file, 'r') as f:
                    self.source_mappings[db_type] = yaml.safe_load(f)
    
    def get_source_mapping(self, db_type: str) -> Dict:
        """Get source mapping for a database type"""
        return self.source_mappings.get(db_type.lower(), {})


class CanonicalColumn(Column):
    """
    Column in canonical form with additional metadata
    """
    def __init__(self, name, type_, nullable, default, metadata=None):
        super().__init__(name, type_, nullable, default)
        self.metadata = metadata or {}
    
    def __repr__(self):
        return f"CanonicalColumn(name={self.name}, canonical_type={self.type})"


class CanonicalTable(Table):
    """
    Table in canonical form (without deferred FKs)
    """
    def __init__(self, name):
        super().__init__(name)
        self.inline_fks = []      # FKs safe to create inline
        self.deferred_fks = []    # FKs to apply later (stored separately)
    
    def __repr__(self):
        return (
            f"CanonicalTable(name={self.name}, "
            f"columns={len(self.columns)}, "
            f"inline_fks={len(self.inline_fks)}, "
            f"deferred_fks={len(self.deferred_fks)})"
        )


class CanonicalSchema(Schema):
    """
    Schema in canonical form
    """
    def __init__(self, name):
        super().__init__(name)
    
    def __repr__(self):
        return f"CanonicalSchema(name={self.name}, tables={len(self.tables)})"


class CanonicalFormConverter:
    """
    Converts extracted source schema to canonical form.
    - Removes deferred FKs and stores them in registry
    - Applies source DB type mappings to column types
    - Preserves inline FKs
    """
    
    def __init__(self, source_db_type: str, rules_path: str = None, rules_base_path: str = None):
        """
        Args:
            source_db_type: 'mssql', 'mysql', 'oracle', or 'postgres'
            rules_path: Path to canonical_form/rules directory (alternative parameter name)
            rules_base_path: Path to canonical_form/rules directory
        """
        self.source_db_type = source_db_type.lower()
        # Support both parameter names for flexibility
        base_path = rules_path or rules_base_path
        self.type_loader = TypeMappingLoader(base_path)
        self.source_mappings = self.type_loader.get_source_mapping(source_db_type)
        self.deferred_fk_registry = DeferredFKRegistry(source_db_type)
    
    def convert(
        self,
        extracted_schema,
        fk_deferral_analyzer: FKDeferralAnalyzer = None
    ):
        """
        Convert extracted schema to canonical form.
        
        Args:
            extracted_schema: Schema or Database object from extractor
            fk_deferral_analyzer: FKDeferralAnalyzer instance with analyzed FKs
            
        Returns:
            Tuple of (canonical_schema, deferred_fk_registry) if input is Schema,
            or Database with converted schemas if input is Database
        """
        # Handle Database objects (convert all schemas)
        if isinstance(extracted_schema, Database):
            canonical_db = Database()
            for schema in extracted_schema.schemas:
                canonical_schema = self._convert_schema(schema, fk_deferral_analyzer)
                canonical_db.schemas.append(canonical_schema)
            return canonical_db
        
        # Handle single Schema objects
        return self._convert_schema(extracted_schema, fk_deferral_analyzer)
    
    def _convert_schema(
        self,
        extracted_schema: Schema,
        fk_deferral_analyzer: FKDeferralAnalyzer = None
    ) -> CanonicalSchema:
        """
        Convert a single schema to canonical form.
        
        Args:
            extracted_schema: Schema object from extractor
            fk_deferral_analyzer: FKDeferralAnalyzer instance with analyzed FKs
            
        Returns:
            CanonicalSchema object (deferred_fk_registry is stored in self)
        """
        canonical_schema = CanonicalSchema(extracted_schema.name)
        
        # Map deferred FKs if analyzer provided
        deferred_fks_set = set()
        if fk_deferral_analyzer:
            for deferred_fk in fk_deferral_analyzer.deferred_fks:
                deferred_fks_set.add((deferred_fk.table_name, deferred_fk.fk.column))
        
        # Convert each table
        for table in extracted_schema.tables:
            canonical_table = self._convert_table(table, deferred_fks_set)
            canonical_schema.tables.append(canonical_table)
        
        return canonical_schema
    
    def _convert_table(
        self,
        source_table: Table,
        deferred_fks_set: set
    ) -> CanonicalTable:
        """
        Convert a single table to canonical form
        """
        canonical_table = CanonicalTable(source_table.name)
        
        # Convert columns
        for col in source_table.columns:
            canonical_col = self._convert_column(col)
            canonical_table.columns.append(canonical_col)
        
        # Copy primary key
        canonical_table.primary_key = source_table.primary_key.copy()
        
        # Separate inline and deferred FKs
        for fk in source_table.foreign_keys:
            if (source_table.name, fk.column) in deferred_fks_set:
                # This FK is deferred - store in registry and note it on table
                self.deferred_fk_registry.add_from_fk_object(
                    table_name=source_table.name,
                    fk=fk,
                    reason="deferred_by_fk_analyzer"
                )
                canonical_table.deferred_fks.append(fk)
            else:
                # This FK is safe to create inline
                canonical_table.inline_fks.append(fk)
                canonical_table.foreign_keys.append(fk)  # Also add to main FK list
        
        return canonical_table
    
    def _convert_column(self, source_col: Column) -> CanonicalColumn:
        """
        Convert a column's type to canonical form using source mappings
        """
        source_type = source_col.type.upper()
        
        # Look up the mapping
        mapping = self.source_mappings.get(source_type, {})
        
        if not mapping:
            # Type not found in mappings - keep as is (with warning)
            canonical_col = CanonicalColumn(
                name=source_col.name,
                type_=source_col.type,
                nullable=source_col.nullable,
                default=source_col.default,
                metadata={'unmapped_type': source_type, 'warning': 'Type not found in source mappings'}
            )
        else:
            # Handle conditional rules (MySQL TINYINT can be BOOLEAN)
            canonical_type = self._apply_mapping_rules(source_type, mapping, source_col)
            
            # Extract metadata
            metadata = mapping.get('metadata', {}).copy()
            if 'warning' in mapping:
                metadata['warning'] = mapping['warning']
            if 'notes' in mapping:
                metadata['notes'] = mapping['notes']
            
            # Preserve source column's actual metadata
            if hasattr(source_col, 'metadata'):
                metadata['source_metadata'] = source_col.metadata
            
            canonical_col = CanonicalColumn(
                name=source_col.name,
                type_=canonical_type,
                nullable=source_col.nullable,
                default=source_col.default,
                metadata=metadata
            )
        
        return canonical_col
    
    def _apply_mapping_rules(self, source_type: str, mapping: Dict, source_col: Column) -> str:
        """
        Apply conditional rules from mapping (e.g., MySQL TINYINT with length=1 → BOOLEAN)
        """
        # Check if there are rules
        if 'rules' in mapping:
            # For now, simple implementation - just use first matching rule
            # More sophisticated rule engine can be added later
            rules = mapping['rules']
            for rule in rules:
                # Just use the first rule's canonical type for now
                # (Rules evaluation would need more context about column properties)
                if 'canonical' in rule:
                    return rule['canonical']
        
        # Default: use direct canonical mapping
        return mapping.get('canonical', source_type)
    
    def get_deferred_fk_registry(self) -> DeferredFKRegistry:
        """Get the deferred FK registry"""
        return self.deferred_fk_registry
    
    def __repr__(self):
        return (
            f"CanonicalFormConverter(source={self.source_db_type}, "
            f"deferred_fks={self.deferred_fk_registry.count()})"
        )

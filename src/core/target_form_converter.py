import yaml
from typing import Dict, List, Tuple, Any
from pathlib import Path
from .canonical_form_converter import CanonicalSchema, CanonicalTable, CanonicalColumn
from .models import Database


class TargetTypeMappingLoader:
    """
    Loads target type mapping YAML files from canonical_form/rules/target_mappings
    """
    
    def __init__(self, rules_base_path: str = None):
        """
        Args:
            rules_base_path: Path to canonical_form/rules directory
        """
        if rules_base_path is None:
            current_dir = Path(__file__).parent.parent
            rules_base_path = current_dir / "canonical_form" / "rules"
        
        self.rules_path = Path(rules_base_path)
        self.target_mappings = {}
        self._load_mappings()
    
    def _load_mappings(self) -> None:
        """Load all target mapping files"""
        mappings_dir = self.rules_path / "target_mappings"
        
        for db_type in ['mssql', 'mysql', 'oracle', 'postgres']:
            mapping_file = mappings_dir / f"{db_type}.yaml"
            if mapping_file.exists():
                with open(mapping_file, 'r') as f:
                    self.target_mappings[db_type] = yaml.safe_load(f)
    
    def get_target_mapping(self, db_type: str) -> Dict:
        """Get target mapping for a database type"""
        return self.target_mappings.get(db_type.lower(), {})


class TargetColumn(CanonicalColumn):
    """
    Column in target form (with target database type)
    """
    def __init__(self, name, canonical_type, target_type, nullable, default, metadata=None):
        super().__init__(name, canonical_type, nullable, default, metadata)
        self.target_type = target_type  # The actual type for target DB
    
    def __repr__(self):
        return (
            f"TargetColumn(name={self.name}, "
            f"canonical={self.type}, "
            f"target={self.target_type})"
        )


class TargetTable(CanonicalTable):
    """
    Table in target form (all columns have target DB types)
    """
    def __init__(self, name):
        super().__init__(name)
    
    def __repr__(self):
        return (
            f"TargetTable(name={self.name}, "
            f"columns={len(self.columns)}, "
            f"inline_fks={len(self.inline_fks)}, "
            f"deferred_fks={len(self.deferred_fks)})"
        )


class TargetSchema:
    """
    Schema in target database form
    """
    def __init__(self, name, target_db_type: str):
        self.name = name
        self.target_db_type = target_db_type
        self.tables: List[TargetTable] = []
    
    def __repr__(self):
        return (
            f"TargetSchema(name={self.name}, "
            f"target_db={self.target_db_type}, "
            f"tables={len(self.tables)})"
        )


class TargetFormConverter:
    """
    Converts canonical form to target database form.
    - Applies target DB type mappings to all columns
    - Handles conditional rules (string sizes, binary sizes, etc.)
    - Preserves deferred FKs information
    - Generates appropriate DDL for target database
    """
    
    def __init__(self, target_db_type: str, rules_path: str = None, rules_base_path: str = None):
        """
        Args:
            target_db_type: 'mssql', 'mysql', 'oracle', or 'postgres'
            rules_path: Path to canonical_form/rules directory (alternative parameter name)
            rules_base_path: Path to canonical_form/rules directory
        """
        self.target_db_type = target_db_type.lower()
        # Support both parameter names for flexibility
        base_path = rules_path or rules_base_path
        self.type_loader = TargetTypeMappingLoader(base_path)
        self.target_mappings = self.type_loader.get_target_mapping(target_db_type)
    
    def convert(self, canonical_input):
        """
        Convert canonical schema to target database form.
        
        Args:
            canonical_input: CanonicalSchema or Database object
            
        Returns:
            TargetSchema or Database with all columns mapped to target DB types
        """
        # Handle Database objects (convert all schemas)
        if isinstance(canonical_input, Database):
            target_db = Database()
            for schema in canonical_input.schemas:
                target_schema = self._convert_schema(schema)
                target_db.schemas.append(target_schema)
            return target_db
        
        # Handle single CanonicalSchema objects
        return self._convert_schema(canonical_input)
    
    def _convert_schema(self, canonical_schema: CanonicalSchema) -> TargetSchema:
        """
        Convert a single canonical schema to target form.
        
        Args:
            canonical_schema: CanonicalSchema from CanonicalFormConverter
            
        Returns:
            TargetSchema with all columns mapped to target DB types
        """
        target_schema = TargetSchema(
            canonical_schema.name,
            self.target_db_type
        )
        
        # Convert each table
        for canonical_table in canonical_schema.tables:
            target_table = self._convert_table(canonical_table)
            target_schema.tables.append(target_table)
        
        return target_schema
    
    def _convert_table(self, canonical_table: CanonicalTable) -> TargetTable:
        """
        Convert a canonical table to target form
        """
        target_table = TargetTable(canonical_table.name)
        
        # Convert columns
        for col in canonical_table.columns:
            target_col = self._convert_column(col)
            target_table.columns.append(target_col)
        
        # Copy primary key and FK info (but without deferred FKs in main list)
        target_table.primary_key = canonical_table.primary_key.copy()
        target_table.inline_fks = canonical_table.inline_fks.copy()
        target_table.deferred_fks = canonical_table.deferred_fks.copy()
        target_table.foreign_keys = canonical_table.inline_fks.copy()
        
        return target_table
    
    def _convert_column(self, canonical_col: CanonicalColumn) -> TargetColumn:
        """
        Convert a canonical column to target database type
        """
        canonical_type = canonical_col.type.upper()
        
        # Look up the target mapping
        mapping = self.target_mappings.get(canonical_type, {})
        
        if not mapping:
            # Type not found in target mappings
            target_type = f"UNKNOWN({canonical_type})"
            metadata = canonical_col.metadata.copy() if canonical_col.metadata else {}
            metadata['warning'] = f"Canonical type '{canonical_type}' not found in target mappings"
        else:
            # Apply conditional rules
            target_type = self._apply_target_rules(
                canonical_type,
                mapping,
                canonical_col
            )
            
            # Preserve metadata
            metadata = canonical_col.metadata.copy() if canonical_col.metadata else {}
            if 'warning' in mapping:
                metadata['target_warning'] = mapping['warning']
            if 'notes' in mapping:
                metadata['target_notes'] = mapping['notes']
        
        target_col = TargetColumn(
            name=canonical_col.name,
            canonical_type=canonical_type,
            target_type=target_type,
            nullable=canonical_col.nullable,
            default=canonical_col.default,
            metadata=metadata
        )
        
        return target_col
    
    def _apply_target_rules(
        self,
        canonical_type: str,
        mapping: Dict,
        canonical_col: CanonicalColumn
    ) -> str:
        """
        Apply conditional rules from target mapping.
        Examples:
        - STRING with length=50 -> VARCHAR(50) or NVARCHAR(50) depending on rules
        - BINARY with length=256 -> VARBINARY(256) or BLOB depending on DB limit
        """
        
        # Check for conditional rules
        if 'rules' in mapping:
            rules = mapping['rules']
            for rule in rules:
                # Evaluate condition
                if self._evaluate_condition(rule.get('if'), canonical_col):
                    return rule.get('target', mapping.get('target', canonical_type))
        
        # Default: use target type template
        target_template = mapping.get('target', canonical_type)
        
        # Handle parameter substitution for DECIMAL, STRING, BINARY
        return self._substitute_parameters(target_template, canonical_col)
    
    def _evaluate_condition(self, condition: str, col: CanonicalColumn) -> bool:
        """
        Evaluate conditional rule like 'length > 0 and length <= 8000'
        """
        if not condition:
            return True
        
        # Extract metadata
        metadata = col.metadata or {}
        length = metadata.get('length', 0)
        precision = metadata.get('precision', 0)
        scale = metadata.get('scale', 0)
        max_length = metadata.get('max_length', 0)
        
        # Create evaluation context
        context = {
            'length': length,
            'precision': precision,
            'scale': scale,
            'max_length': max_length,
            'unlimited': length == 'unlimited' or max_length == 'unlimited'
        }
        
        try:
            return eval(condition, {"__builtins__": {}}, context)
        except:
            # If evaluation fails, assume True (use this rule)
            return True
    
    def _substitute_parameters(self, target_template: str, col: CanonicalColumn) -> str:
        """
        Substitute parameters in target type template.
        Examples:
        - DECIMAL({precision}, {scale}) -> DECIMAL(19, 4)
        - VARCHAR({length}) -> VARCHAR(50)
        """
        if '{' not in target_template:
            return target_template
        
        metadata = col.metadata or {}
        
        # Prepare substitutions
        subs = {
            'precision': metadata.get('precision', ''),
            'scale': metadata.get('scale', ''),
            'length': metadata.get('length', ''),
            'max_length': metadata.get('max_length', '')
        }
        
        # Only substitute non-empty values
        for key, value in subs.items():
            if value and value != 'unlimited':
                target_template = target_template.replace(f'{{{key}}}', str(value))
        
        return target_template
    
    def generate_create_table_sql(self, target_schema: TargetSchema) -> List[str]:
        """
        Generate CREATE TABLE statements for target database.
        Only includes inline FKs, not deferred FKs.
        
        Returns:
            List of SQL statements (one per table)
        """
        statements = []
        
        for target_table in target_schema.tables:
            sql = self._generate_create_table_statement(target_table)
            statements.append(sql)
        
        return statements
    
    def _generate_create_table_statement(self, target_table: TargetTable) -> str:
        """
        Generate CREATE TABLE statement for a single table
        Delegates to database-specific generator
        """
        if self.target_db_type == 'mssql':
            return self._generate_mssql_ddl(target_table)
        elif self.target_db_type == 'mysql':
            return self._generate_mysql_ddl(target_table)
        elif self.target_db_type == 'postgres':
            return self._generate_postgres_ddl(target_table)
        elif self.target_db_type == 'oracle':
            return self._generate_oracle_ddl(target_table)
        else:
            # Fallback to generic DDL
            return self._generate_generic_ddl(target_table)
    
    def quote_identifier(self, name: str) -> str:
        """
        Quote identifiers according to target database conventions.
        Oracle: Returns uppercase unquoted for simplicity (Oracle defaults to uppercase)
        """
        if self.target_db_type == 'mssql':
            return f"[{name}]"
        elif self.target_db_type == 'mysql':
            return f"`{name}`"
        elif self.target_db_type == 'oracle':
            # Oracle: return uppercase, unquoted (Oracle defaults to uppercase)
            # For case-sensitive identifiers, would need quotes
            return name.upper()
        else:  # postgres
            return f'"{name}"'
    
    def get_auto_increment_syntax(self, column_name: str, start_value: int = 1) -> str:
        """
        Generate auto-increment/identity syntax for target database
        """
        if self.target_db_type == 'mssql':
            return f"{self.quote_identifier(column_name)} BIGINT IDENTITY({start_value},1) PRIMARY KEY"
        elif self.target_db_type == 'mysql':
            return f"{self.quote_identifier(column_name)} BIGINT AUTO_INCREMENT PRIMARY KEY"
        elif self.target_db_type == 'postgres':
            return f"{self.quote_identifier(column_name)} BIGSERIAL PRIMARY KEY"
        elif self.target_db_type == 'oracle':
            return f"{self.quote_identifier(column_name)} NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY"
        else:
            return f"{self.quote_identifier(column_name)} BIGINT"
    
    def _generate_generic_ddl(self, target_table: TargetTable) -> str:
        """
        Generate generic CREATE TABLE statement (fallback)
        """
        lines = [f"CREATE TABLE {target_table.name} ("]
        
        col_defs = []
        for col in target_table.columns:
            col_def = f"    {col.name} {col.target_type}"
            if not col.nullable:
                col_def += " NOT NULL"
            if col.default:
                col_def += f" DEFAULT {col.default}"
            col_defs.append(col_def)
        
        # Primary key
        if target_table.primary_key:
            pk_cols = ", ".join(target_table.primary_key)
            col_defs.append(f"    PRIMARY KEY ({pk_cols})")
        
        # Foreign keys
        for fk in target_table.inline_fks:
            fk_def = (
                f"    FOREIGN KEY ({fk.column}) "
                f"REFERENCES {fk.referenced_table}({fk.referenced_column})"
            )
            col_defs.append(fk_def)
        
        lines.append(",\n".join(col_defs))
        lines.append(");")
        
        return "\n".join(lines)
    
    def _generate_mssql_ddl(self, target_table: TargetTable) -> str:
        """
        Generate SQL Server specific CREATE TABLE statement
        - Uses square bracket quoting: [table_name]
        - IDENTITY for auto-increment
        - Specific constraint naming
        """
        table_name = self.quote_identifier(target_table.name)
        lines = [f"CREATE TABLE {table_name} ("]
        
        col_defs = []
        for col in target_table.columns:
            col_name = self.quote_identifier(col.name)
            col_def = f"    {col_name} {col.target_type}"
            if not col.nullable:
                col_def += " NOT NULL"
            if col.default:
                col_def += f" DEFAULT {col.default}"
            col_defs.append(col_def)
        
        # Primary key
        if target_table.primary_key:
            pk_cols = ", ".join([self.quote_identifier(c) for c in target_table.primary_key])
            col_defs.append(f"    PRIMARY KEY ({pk_cols})")
        
        # Foreign keys with constraint naming
        for fk in target_table.inline_fks:
            constraint_name = f"fk_{target_table.name}_{fk.column}"
            fk_col = self.quote_identifier(fk.column)
            ref_table = self.quote_identifier(fk.referenced_table)
            ref_col = self.quote_identifier(fk.referenced_column)
            fk_def = (
                f"    CONSTRAINT [{constraint_name}] "
                f"FOREIGN KEY ({fk_col}) "
                f"REFERENCES {ref_table}({ref_col})"
            )
            col_defs.append(fk_def)
        
        lines.append(",\n".join(col_defs))
        lines.append(");")
        
        return "\n".join(lines)
    
    def _generate_mysql_ddl(self, target_table: TargetTable) -> str:
        """
        Generate MySQL specific CREATE TABLE statement
        - Uses backtick quoting: `table_name`
        - AUTO_INCREMENT for auto-increment
        - ENGINE specification
        """
        table_name = self.quote_identifier(target_table.name)
        lines = [f"CREATE TABLE {table_name} ("]
        
        col_defs = []
        for col in target_table.columns:
            col_name = self.quote_identifier(col.name)
            col_def = f"    {col_name} {col.target_type}"
            if not col.nullable:
                col_def += " NOT NULL"
            if col.default:
                col_def += f" DEFAULT {col.default}"
            col_defs.append(col_def)
        
        # Primary key
        if target_table.primary_key:
            pk_cols = ", ".join([self.quote_identifier(c) for c in target_table.primary_key])
            col_defs.append(f"    PRIMARY KEY ({pk_cols})")
        
        # Foreign keys with constraint naming
        for fk in target_table.inline_fks:
            constraint_name = f"fk_{target_table.name}_{fk.column}"
            fk_col = self.quote_identifier(fk.column)
            ref_table = self.quote_identifier(fk.referenced_table)
            ref_col = self.quote_identifier(fk.referenced_column)
            fk_def = (
                f"    CONSTRAINT `{constraint_name}` "
                f"FOREIGN KEY ({fk_col}) "
                f"REFERENCES {ref_table}({ref_col})"
            )
            col_defs.append(fk_def)
        
        lines.append(",\n".join(col_defs))
        lines.append(f") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;")
        
        return "\n".join(lines)
    
    def _generate_postgres_ddl(self, target_table: TargetTable) -> str:
        """
        Generate PostgreSQL specific CREATE TABLE statement
        - Uses double-quote quoting: "table_name"
        - SERIAL for auto-increment (handled in type conversion)
        - Clean constraint syntax
        """
        table_name = self.quote_identifier(target_table.name)
        lines = [f"CREATE TABLE {table_name} ("]
        
        col_defs = []
        for col in target_table.columns:
            col_name = self.quote_identifier(col.name)
            col_def = f"    {col_name} {col.target_type}"
            if not col.nullable:
                col_def += " NOT NULL"
            if col.default:
                col_def += f" DEFAULT {col.default}"
            col_defs.append(col_def)
        
        # Primary key
        if target_table.primary_key:
            pk_cols = ", ".join([self.quote_identifier(c) for c in target_table.primary_key])
            col_defs.append(f"    PRIMARY KEY ({pk_cols})")
        
        # Foreign keys with constraint naming
        for fk in target_table.inline_fks:
            constraint_name = f"fk_{target_table.name}_{fk.column}"
            fk_col = self.quote_identifier(fk.column)
            ref_table = self.quote_identifier(fk.referenced_table)
            ref_col = self.quote_identifier(fk.referenced_column)
            fk_def = (
                f"    CONSTRAINT {constraint_name} "
                f"FOREIGN KEY ({fk_col}) "
                f"REFERENCES {ref_table}({ref_col})"
            )
            col_defs.append(fk_def)
        
        lines.append(",\n".join(col_defs))
        lines.append(");")
        
        return "\n".join(lines)
    
    def _generate_oracle_ddl(self, target_table: TargetTable) -> str:
        """
        Generate Oracle specific CREATE TABLE statement
        - No quoting for identifiers (Oracle defaults to uppercase)
        - NUMBER type for numeric values
        - GENERATED ALWAYS AS IDENTITY for auto-increment (Oracle 12c+)
        """
        # Oracle typically uses uppercase for unquoted identifiers
        table_name = target_table.name.upper()
        lines = [f"CREATE TABLE {table_name} ("]
        
        col_defs = []
        for col in target_table.columns:
            col_name = col.name.upper()
            col_def = f"    {col_name} {col.target_type}"
            if not col.nullable:
                col_def += " NOT NULL"
            if col.default:
                col_def += f" DEFAULT {col.default}"
            col_defs.append(col_def)
        
        # Primary key
        if target_table.primary_key:
            pk_cols = ", ".join([c.upper() for c in target_table.primary_key])
            col_defs.append(f"    PRIMARY KEY ({pk_cols})")
        
        # Foreign keys with constraint naming
        for fk in target_table.inline_fks:
            constraint_name = f"fk_{target_table.name}_{fk.column}".upper()
            fk_col = fk.column.upper()
            ref_table = fk.referenced_table.upper()
            ref_col = fk.referenced_column.upper()
            fk_def = (
                f"    CONSTRAINT {constraint_name} "
                f"FOREIGN KEY ({fk_col}) "
                f"REFERENCES {ref_table}({ref_col})"
            )
            col_defs.append(fk_def)
        
        lines.append(",\n".join(col_defs))
        lines.append(");")
        
        return "\n".join(lines)
    
    def __repr__(self):
        return (
            f"TargetFormConverter(target_db={self.target_db_type})"
        )


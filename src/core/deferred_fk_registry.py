import json
from typing import List, Dict, Any
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class DeferredFKRecord:
    """
    Stores a deferred FK for later re-establishment
    """
    source_db_type: str          # mssql, mysql, oracle, postgres
    table_name: str
    column_name: str
    referenced_table: str
    referenced_schema: str
    referenced_column: str
    constraint_name: str = None
    reason: str = None           # 'self_reference', 'circular_cycle', etc.
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    def __repr__(self):
        return (
            f"DeferredFK({self.table_name}.{self.column_name} -> "
            f"{self.referenced_schema}.{self.referenced_table}.{self.referenced_column})"
        )


class DeferredFKRegistry:
    """
    Manages deferred foreign keys throughout the migration pipeline.
    Stores them during canonical form conversion and re-establishes them post-migration.
    """
    
    def __init__(self, source_db_type: str):
        """
        Args:
            source_db_type: 'mssql', 'mysql', 'oracle', or 'postgres'
        """
        self.source_db_type = source_db_type
        self.deferred_fks: List[DeferredFKRecord] = []
        self.created_at = datetime.now().isoformat()
    
    def add_deferred_fk(
        self,
        table_name: str,
        column_name: str,
        referenced_table: str,
        referenced_schema: str,
        referenced_column: str,
        constraint_name: str = None,
        reason: str = None
    ) -> None:
        """
        Register a deferred foreign key
        """
        record = DeferredFKRecord(
            source_db_type=self.source_db_type,
            table_name=table_name,
            column_name=column_name,
            referenced_table=referenced_table,
            referenced_schema=referenced_schema,
            referenced_column=referenced_column,
            constraint_name=constraint_name,
            reason=reason
        )
        self.deferred_fks.append(record)
    
    def add_from_fk_object(self, table_name: str, fk, reason: str = None) -> None:
        """
        Convenience method to add from ForeignKey model object
        """
        self.add_deferred_fk(
            table_name=table_name,
            column_name=fk.column,
            referenced_table=fk.referenced_table,
            referenced_schema=fk.referenced_schema,
            referenced_column=fk.referenced_column,
            reason=reason
        )
    
    def get_deferred_fks_for_table(self, table_name: str) -> List[DeferredFKRecord]:
        """Get all deferred FKs for a specific table"""
        return [fk for fk in self.deferred_fks if fk.table_name == table_name]
    
    def get_all_deferred_fks(self) -> List[DeferredFKRecord]:
        """Get all deferred FKs"""
        return self.deferred_fks.copy()
    
    def count(self) -> int:
        """Get count of deferred FKs"""
        return len(self.deferred_fks)
    
    def save_to_json(self, filepath: str) -> None:
        """
        Persist deferred FKs to JSON file for later retrieval
        """
        data = {
            'source_db_type': self.source_db_type,
            'created_at': self.created_at,
            'deferred_fks': [fk.to_dict() for fk in self.deferred_fks],
            'count': len(self.deferred_fks)
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    @classmethod
    def load_from_json(cls, filepath: str) -> 'DeferredFKRegistry':
        """
        Load deferred FKs from persisted JSON file
        """
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        registry = cls(data['source_db_type'])
        registry.created_at = data.get('created_at', datetime.now().isoformat())
        
        for fk_data in data.get('deferred_fks', []):
            registry.add_deferred_fk(
                table_name=fk_data['table_name'],
                column_name=fk_data['column_name'],
                referenced_table=fk_data['referenced_table'],
                referenced_schema=fk_data['referenced_schema'],
                referenced_column=fk_data['referenced_column'],
                constraint_name=fk_data.get('constraint_name'),
                reason=fk_data.get('reason')
            )
        
        return registry
    
    def generate_reestablish_statements(self, target_db_type: str) -> List[str]:
        """
        Generate SQL statements to re-establish deferred FKs in the target database.
        
        Args:
            target_db_type: 'mssql', 'mysql', 'oracle', or 'postgres'
            
        Returns:
            List of SQL statements
        """
        statements = []
        
        for fk in self.deferred_fks:
            stmt = self._generate_fk_statement(fk, target_db_type)
            if stmt:
                statements.append(stmt)
        
        return statements
    
    def _generate_fk_statement(self, fk: DeferredFKRecord, target_db_type: str) -> str:
        """
        Generate FK constraint SQL based on target database type.
        Uses database-specific quoting and syntax.
        """
        target_db_type = target_db_type.lower()
        constraint_name = fk.constraint_name or f"fk_{fk.table_name}_{fk.column_name}"
        
        if target_db_type == 'mssql':
            return self._generate_mssql_fk(fk, constraint_name)
        elif target_db_type == 'mysql':
            return self._generate_mysql_fk(fk, constraint_name)
        elif target_db_type == 'oracle':
            return self._generate_oracle_fk(fk, constraint_name)
        elif target_db_type == 'postgres':
            return self._generate_postgres_fk(fk, constraint_name)
        
        return None
    
    def _generate_mssql_fk(self, fk: DeferredFKRecord, constraint_name: str) -> str:
        """Generate SQL Server specific FK statement"""
        return (
            f"ALTER TABLE [{fk.table_name}] "
            f"ADD CONSTRAINT [{constraint_name}] "
            f"FOREIGN KEY ([{fk.column_name}]) "
            f"REFERENCES [{fk.referenced_table}]([{fk.referenced_column}]);"
        )
    
    def _generate_mysql_fk(self, fk: DeferredFKRecord, constraint_name: str) -> str:
        """Generate MySQL specific FK statement"""
        return (
            f"ALTER TABLE `{fk.table_name}` "
            f"ADD CONSTRAINT `{constraint_name}` "
            f"FOREIGN KEY (`{fk.column_name}`) "
            f"REFERENCES `{fk.referenced_table}`(`{fk.referenced_column}`);"
        )
    
    def _generate_oracle_fk(self, fk: DeferredFKRecord, constraint_name: str) -> str:
        """Generate Oracle specific FK statement"""
        return (
            f"ALTER TABLE {fk.table_name.upper()} "
            f"ADD CONSTRAINT {constraint_name.upper()} "
            f"FOREIGN KEY ({fk.column_name.upper()}) "
            f"REFERENCES {fk.referenced_table.upper()}({fk.referenced_column.upper()});"
        )
    
    def _generate_postgres_fk(self, fk: DeferredFKRecord, constraint_name: str) -> str:
        """Generate PostgreSQL specific FK statement"""
        return (
            f'ALTER TABLE "{fk.table_name}" '
            f'ADD CONSTRAINT {constraint_name} '
            f'FOREIGN KEY ("{fk.column_name}") '
            f'REFERENCES "{fk.referenced_table}"("{fk.referenced_column}");'
        )
    
    def __repr__(self):
        return (
            f"DeferredFKRegistry(source={self.source_db_type}, "
            f"count={len(self.deferred_fks)})"
        )

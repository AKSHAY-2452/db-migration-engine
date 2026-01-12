"""
Database-specific FK SQL generation for different platforms.
Handles syntax differences across MSSQL, MySQL, Oracle, and PostgreSQL.
"""


class FKSQLGenerator:
    """Generates database-specific FK SQL statements"""
    
    @staticmethod
    def generate(schema_name, deferred_fk, target_db_type='postgres'):
        """
        Generate FK SQL statement for target database type.
        
        Args:
            schema_name: Schema name (used by some databases)
            deferred_fk: DeferredFK object containing FK information
            target_db_type: Target database type ('mssql', 'mysql', 'oracle', 'postgres')
        
        Returns:
            SQL ALTER TABLE statement appropriate for target database
        """
        fk = deferred_fk.fk
        table = deferred_fk.table_name
        constraint_name = f"fk_{table}_{fk.column}"
        
        target_db_type = target_db_type.lower()
        
        if target_db_type == 'mssql':
            return FKSQLGenerator._generate_mssql_fk(schema_name, table, fk, constraint_name)
        elif target_db_type == 'mysql':
            return FKSQLGenerator._generate_mysql_fk(schema_name, table, fk, constraint_name)
        elif target_db_type == 'oracle':
            return FKSQLGenerator._generate_oracle_fk(schema_name, table, fk, constraint_name)
        elif target_db_type == 'postgres':
            return FKSQLGenerator._generate_postgres_fk(schema_name, table, fk, constraint_name)
        else:
            return FKSQLGenerator._generate_postgres_fk(schema_name, table, fk, constraint_name)  # Default

    @staticmethod
    def _generate_mssql_fk(schema_name, table, fk, constraint_name):
        """SQL Server specific FK syntax"""
        return (
            f"ALTER TABLE [{schema_name}].[{table}]\n"
            f"ADD CONSTRAINT [{constraint_name}]\n"
            f"FOREIGN KEY ([{fk.column}])\n"
            f"REFERENCES [{schema_name}].[{fk.referenced_table}]([{fk.referenced_column}]);"
        )

    @staticmethod
    def _generate_mysql_fk(schema_name, table, fk, constraint_name):
        """MySQL specific FK syntax"""
        return (
            f"ALTER TABLE `{schema_name}`.`{table}`\n"
            f"ADD CONSTRAINT `{constraint_name}`\n"
            f"FOREIGN KEY (`{fk.column}`)\n"
            f"REFERENCES `{schema_name}`.`{fk.referenced_table}`(`{fk.referenced_column}`);"
        )

    @staticmethod
    def _generate_oracle_fk(schema_name, table, fk, constraint_name):
        """Oracle specific FK syntax"""
        return (
            f"ALTER TABLE {schema_name}.{table.upper()}\n"
            f"ADD CONSTRAINT {constraint_name.upper()}\n"
            f"FOREIGN KEY ({fk.column.upper()})\n"
            f"REFERENCES {schema_name}.{fk.referenced_table.upper()}({fk.referenced_column.upper()});"
        )

    @staticmethod
    def _generate_postgres_fk(schema_name, table, fk, constraint_name):
        """PostgreSQL specific FK syntax"""
        return (
            f'ALTER TABLE "{schema_name}"."{table}"\n'
            f'ADD CONSTRAINT {constraint_name}\n'
            f'FOREIGN KEY ("{fk.column}")\n'
            f'REFERENCES "{schema_name}"."{fk.referenced_table}"("{fk.referenced_column}");'
        )


def generate_fk_sql(schema_name, deferred_fk, target_db_type='postgres'):
    """Convenience function for FK SQL generation"""
    return FKSQLGenerator.generate(schema_name, deferred_fk, target_db_type)

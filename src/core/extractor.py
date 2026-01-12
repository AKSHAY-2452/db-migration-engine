from sqlalchemy import create_engine, inspect
from .models import Database, Schema, Table, Column, ForeignKey


class SchemaExtractor:
    """Extracts database schema metadata from a source database connection"""
    
    def extract_schema(self, connection_url: str) -> Database:
        """
        Extract complete schema from a source database.
        
        Args:
            connection_url: SQLAlchemy connection string
            
        Returns:
            Database object with all schemas, tables, columns, and relationships
        """
        return self.extract(connection_url)
    
    def extract(self, connection_url: str) -> Database:
        """
        Extract complete schema from a source database.
        
        Args:
            connection_url: SQLAlchemy connection string
            
        Returns:
            Database object with all schemas, tables, columns, and relationships
        """
        engine = create_engine(connection_url)
        inspector = inspect(engine)

        database = Database()

        for schema_name in inspector.get_schema_names():
            # Skip system schemas
            if schema_name in ("information_schema", "pg_catalog"):
                continue

            schema = Schema(schema_name)

            for table_name in inspector.get_table_names(schema=schema_name):
                table = Table(table_name)

                # ------------------
                # Columns
                # ------------------
                columns = inspector.get_columns(table_name, schema=schema_name)
                for col in columns:
                    column = Column(
                        name=col["name"],
                        type_=col["type"],
                        nullable=col["nullable"],
                        default=col["default"],
                    )
                    table.columns.append(column)

                # ------------------
                # Primary Key
                # ------------------
                pk = inspector.get_pk_constraint(table_name, schema=schema_name)
                table.primary_key = pk.get("constrained_columns", [])

                # ------------------
                # Foreign Keys  
                # ------------------
                foreign_keys = inspector.get_foreign_keys(
                    table_name, schema=schema_name
                )

                for fk in foreign_keys:
                    # fk structure comes from SQLAlchemy
                    # fk = {
                    #   'constrained_columns': ['user_id'],
                    #   'referred_schema': 'public',
                    #   'referred_table': 'users',
                    #   'referred_columns': ['id']
                    # }

                    for col, ref_col in zip(
                        fk["constrained_columns"],
                        fk["referred_columns"],
                    ):
                        table.foreign_keys.append(
                            ForeignKey(
                                column=col,
                                referenced_schema=fk["referred_schema"] or schema_name,
                                referenced_table=fk["referred_table"],
                                referenced_column=ref_col,
                            )
                        )

                schema.tables.append(table)

            database.schemas.append(schema)

        return database


def extract_schema(connection_url: str) -> Database:
    """Convenience function for schema extraction"""
    extractor = SchemaExtractor()
    return extractor.extract(connection_url)

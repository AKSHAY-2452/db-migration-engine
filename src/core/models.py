# models.py
class Column:
    def __init__(self, name, type_, nullable, default):
        self.name = str(name)
        self.type = str(type_)
        self.nullable = nullable
        self.default = default

    def __repr__(self):
        return f"Column(name={self.name}, type={self.type})"


class Table:
    def __init__(self, name):
        self.name = str(name)
        self.columns = []
        self.primary_key = []
        self.foreign_keys = []  

    def __repr__(self):
        return f"Table(name={self.name})"



class Schema:
    def __init__(self, name):
        self.name = str(name)
        self.tables = []

    def __repr__(self):
        return f"Schema(name={self.name})"


class Database:
    def __init__(self):
        self.schemas = []

    def __repr__(self):
        return f"Database(schemas={len(self.schemas)})"

class ForeignKey:
    def __init__(self, column, referenced_schema, referenced_table, referenced_column):
        self.column = str(column)
        self.referenced_schema = str(referenced_schema)
        self.referenced_table = str(referenced_table)
        self.referenced_column = str(referenced_column)

    def __repr__(self):
        return (
            f"ForeignKey({self.column} -> "
            f"{self.referenced_schema}.{self.referenced_table}.{self.referenced_column})"
        )


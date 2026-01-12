from extractor import extract_schema
from dag_builder import DependencyDAG

DB_URL = "postgresql://testuser:testpass@localhost:5432/testdb"

db = extract_schema(DB_URL)

for schema in db.schemas:
    print(f"\nSchema: {schema.name}")
    dag = DependencyDAG(schema)

    print("Dependency graph:")
    for table, deps in dag.graph.items():
        print(f"  {table} -> {list(deps)}")

    print("Has cycle:", dag.has_cycle())
    print("Create-table order:", dag.topological_sort()[::-1])

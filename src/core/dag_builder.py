from collections import defaultdict, deque


class DependencyDAG:
    """
    Builds a table dependency DAG from a Schema object.
    Node  = table name
    Edge  = table -> tables it depends on (FK)
    """

    def __init__(self, schema):
        self.schema = schema
        self.graph = defaultdict(set)
        self._build_graph()

    # -------------------------
    # Build DAG from FKs
    # -------------------------
    def _build_graph(self):
        # Create node for each table
        for table in self.schema.tables:
            self.graph[table.name]

        # Add dependency edges: child -> parent
        for table in self.schema.tables:
            for fk in table.foreign_keys:
                self.graph[table.name].add(fk.referenced_table)

    # -------------------------
    # Cycle detection (DFS)
    # -------------------------
    def has_cycle(self) -> bool:
        visited = set()
        recursion_stack = set()

        def dfs(node):
            visited.add(node)
            recursion_stack.add(node)

            for dependency in self.graph[node]:
                if dependency not in visited:
                    if dfs(dependency):
                        return True
                elif dependency in recursion_stack:
                    return True

            recursion_stack.remove(node)
            return False

        for node in self.graph:
            if node not in visited:
                if dfs(node):
                    return True
        return False

    # -------------------------
    # Topological Sort
    # -------------------------
    def topological_sort(self):
        if self.has_cycle():
            raise Exception("Cycle detected in table dependencies")

        in_degree = {table: 0 for table in self.graph}

        for table, dependencies in self.graph.items():
            for dep in dependencies:
                in_degree[dep] += 1

        queue = deque([t for t, deg in in_degree.items() if deg == 0])
        order = []

        while queue:
            current = queue.popleft()
            order.append(current)

            for dep in self.graph[current]:
                in_degree[dep] -= 1
                if in_degree[dep] == 0:
                    queue.append(dep)

        return order

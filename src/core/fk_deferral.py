class DeferredFK:
    """
    Represents a foreign key that must be applied AFTER data migration
    """
    def __init__(self, table_name, fk):
        self.table_name = table_name
        self.fk = fk

    def __repr__(self):
        return (
            f"DeferredFK({self.table_name}.{self.fk.column} -> "
            f"{self.fk.referenced_table}.{self.fk.referenced_column})"
        )


class FKDeferralAnalyzer:
    def __init__(self, schema, dag):
        """
        schema: Schema object
        dag: DependencyDAG instance
        """
        self.schema = schema
        self.dag = dag

        self.inline_fks = []     # safe to create inline
        self.deferred_fks = []   # must be applied later

    def analyze(self):
        """
        Main entry point
        """
        cycle_edges = self._find_cycle_edges()

        for table in self.schema.tables:
            for fk in table.foreign_keys:

                # Case 1: self-referencing FK
                if table.name == fk.referenced_table:
                    self.deferred_fks.append(
                        DeferredFK(table.name, fk)
                    )

                # Case 2: FK involved in cycle
                elif (table.name, fk.referenced_table) in cycle_edges:
                    self.deferred_fks.append(
                        DeferredFK(table.name, fk)
                    )

                # Case 3: safe FK
                else:
                    self.inline_fks.append((table.name, fk))

        return self.inline_fks, self.deferred_fks

    # --------------------------------------------------
    # Internal: detect which edges participate in cycles
    # --------------------------------------------------
    def _find_cycle_edges(self):
        visited = set()
        stack = []
        cycle_edges = set()

        def dfs(node):
            visited.add(node)
            stack.append(node)

            for dep in self.dag.graph[node]:
                if dep in stack:
                    idx = stack.index(dep)
                    cycle_path = stack[idx:]
                    for i in range(len(cycle_path) - 1):
                        cycle_edges.add(
                            (cycle_path[i], cycle_path[i + 1])
                        )
                elif dep not in visited:
                    dfs(dep)

            stack.pop()

        for node in self.dag.graph:
            if node not in visited:
                dfs(node)

        return cycle_edges

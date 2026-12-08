import csv
from getpass import getpass
from pathlib import Path

from neo4j import GraphDatabase

def main():
    query_file = Path(__file__).with_name("queries.cypher")
    queries = [
        statement.strip()
        for statement in query_file.read_text(encoding="utf-8").split(";")
        if statement.strip()
    ]
    if len(queries) != 5:
        raise ValueError(f"Expected 5 queries in {query_file}, found {len(queries)}")

    project_dir = Path(__file__).resolve().parents[2]
    output_dir = project_dir / "reports" / "graph"
    output_dir.mkdir(parents=True, exist_ok=True)

    password = getpass("Neo4j password: ")
    with GraphDatabase.driver(
        "bolt://neo4j:7687", auth=("neo4j", password)
    ) as driver:
        with driver.session(database="neo4j") as session:
            for number, query in enumerate(queries, start=1):
                result = session.run(query)
                headers = result.keys()
                rows = [record.values() for record in result]

                output_file = output_dir / f"{number}.tsv"
                with output_file.open("w", newline="", encoding="utf-8") as file:
                    writer = csv.writer(file, delimiter="\t")
                    writer.writerow(headers)
                    writer.writerows(rows)

                print(f"{output_file.relative_to(project_dir)} - {len(rows)} data rows")

if __name__ == "__main__":
    main()
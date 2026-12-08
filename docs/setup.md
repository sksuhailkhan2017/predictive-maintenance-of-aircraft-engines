# Setup

Everything runs in Docker containers; nothing else is installed on the host.
Tested on Windows 11 with Docker Desktop (WSL 2), 16 GB RAM, 4 cores.

## 1. Docker Desktop and memory

Give the WSL 2 VM a fixed amount of memory in `C:\Users\<you>\.wslconfig`:

```
[wsl2]
memory=10GB
processors=4
swap=4GB
```

Then `wsl --shutdown` and restart Docker Desktop. Check with
`docker info --format "CPUs={{.NCPU}} Mem={{.MemTotal}}"` (about 10 billion bytes).

If PowerShell refuses to run the `.ps1` scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 2. Configuration

Copy `docker/.env.example` to `docker/.env` (git ignores it) and fill in:

| key | meaning |
|---|---|
| `DATA_DIR` | folder holding `raw/` (forward slashes, about 2 GB free), e.g. `E:/DS8003-data` |
| `NEO4J_PASSWORD` | any password; Neo4j creates the user on its first start |
| `GEMINI_API_KEY` | free key from https://aistudio.google.com/apikey, used by Graph RAG and the demo |

## 3. Iceberg runtime

```powershell
New-Item -ItemType Directory -Force docker\jars | Out-Null
curl.exe -L -o docker\jars\iceberg-spark-runtime-3.5_2.12-1.11.0.jar https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-spark-runtime-3.5_2.12/1.11.0/iceberg-spark-runtime-3.5_2.12-1.11.0.jar
```

The jar is git-ignored. `docker/spark-defaults.conf` puts it on the classpath and defines the
catalog `lakehouse` (Hadoop catalog, warehouse `hdfs://namenode:8020/warehouse`).

## 4. Services

```powershell
docker compose -f docker/docker-compose.yml up -d --build                 # HDFS + Spark
docker compose -f docker/docker-compose.yml --profile graph up -d         # + Neo4j
docker compose -f docker/docker-compose.yml --profile search up -d        # + Elasticsearch
docker compose -f docker/docker-compose.yml --profile demo up -d --build  # + Streamlit demo
```

Neo4j, Elasticsearch and the demo sit behind profiles so they only use memory when needed.

| Service | Container | URL / port on the host |
|---|---|---|
| HDFS namenode | pm-namenode | http://localhost:9870, `hdfs://localhost:8020` |
| HDFS datanode | pm-datanode | 9864 |
| Spark master | pm-spark-master | **http://localhost:18080**, `spark://localhost:7077`, app UI 4040 |
| Spark worker | pm-spark-worker | http://localhost:18081 |
| Neo4j | pm-neo4j | browser **http://localhost:17474**, Bolt **bolt://localhost:17687** |
| Elasticsearch | pm-elasticsearch | http://127.0.0.1:9200 |
| Streamlit demo | pm-demo | http://localhost:8501 |

Spark and Neo4j use host ports 18080/18081/17474/17687 instead of their defaults because
Windows reserves port ranges for Hyper-V (`netsh interface ipv4 show excludedportrange protocol=tcp`
lists them; on the development laptop 7410-7609, 7681-7780 and 8040-8139 were reserved).

Memory limits: namenode 2 GB, datanode 1 GB, Spark master 2 GB, worker 3.5 GB (3 cores, 3 GB for
executors), Neo4j 2 GB, Elasticsearch 2 GB, demo 1 GB.

## 5. How jobs run

The repository is mounted into the Spark containers at `/opt/project` (and read-only into the
namenode for MapReduce), so the current code is always what runs. Spark jobs:

```
docker exec -e PYTHONPATH=/opt/project pm-spark-master /opt/spark/bin/spark-submit /opt/project/<script>.py
```

Plain `python3` in the image does not see PySpark; tests add Spark's Python paths (see README).

## Troubleshooting

| Problem | Fix |
|---|---|
| `ports are not available ... forbidden by its access permissions` | the port is in a Windows reserved range; map another host port in the compose file |
| `ClassNotFoundException ... iceberg` | the jar is missing from `docker/jars/` or its name differs from `spark-defaults.conf` |
| `ModuleNotFoundError: src` | add `-e PYTHONPATH=/opt/project` |
| Neo4j `AuthError` | the password in `.env` changed after the first start; Neo4j keeps the first one (reset by removing the `pm-engines_neo4j-data` volume) |
| Graph RAG prints evidence but no answer | `GEMINI_API_KEY` missing, or the free tier rate limit; the code retries 429/503 |
| Piping text into `docker exec` from Windows PowerShell 5.1 fails strangely | PowerShell adds a byte-order mark; pass values with `-e` instead of stdin |

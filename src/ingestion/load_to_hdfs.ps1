# Copies the raw files into HDFS /raw.
# The namenode container sees the data drive as /data (DATA_DIR in docker/.env).
$ErrorActionPreference = "Stop"

function Invoke-Namenode($cmd) {
    docker exec pm-namenode bash -c $cmd
    if ($LASTEXITCODE -ne 0) { throw "failed: $cmd" }
}

Invoke-Namenode "hdfs dfs -mkdir -p /raw/cmapss /raw/sdr"
Invoke-Namenode "hdfs dfs -put -f /data/raw/cmapss/*_FD00?.txt /raw/cmapss/"
Invoke-Namenode "hdfs dfs -put -f /data/raw/sdr/SDR-*.csv /raw/sdr/"
Invoke-Namenode "hdfs dfs -ls /raw/cmapss /raw/sdr"
Invoke-Namenode "hdfs dfs -du -h /raw"

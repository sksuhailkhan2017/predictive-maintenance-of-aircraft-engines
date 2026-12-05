# Runs the dataset statistics job with Hadoop Streaming inside the namenode
# and saves the result to reports/stats/mapreduce_stats.tsv.
$ErrorActionPreference = "Stop"

$job = "hdfs dfs -rm -r -f -skipTrash /stats/mapreduce; " +
       "hadoop jar /opt/hadoop/share/hadoop/tools/lib/hadoop-streaming-3.4.3.jar " +
       "-D mapreduce.job.reduces=1 -D mapreduce.local.map.tasks.maximum=2 " +
       "-files /opt/project/mapreduce/mapper.py,/opt/project/mapreduce/reducer.py " +
       "-mapper 'python3 mapper.py' -reducer 'python3 reducer.py' " +
       "-input /raw/cmapss -input /raw/sdr -output /stats/mapreduce"
docker exec pm-namenode bash -c $job
if ($LASTEXITCODE -ne 0) { throw "mapreduce job failed" }

New-Item -ItemType Directory -Force reports\stats | Out-Null
docker exec pm-namenode hdfs dfs -cat /stats/mapreduce/part-00000 |
    Set-Content reports\stats\mapreduce_stats.tsv -Encoding utf8
Get-Content reports\stats\mapreduce_stats.tsv |
    Select-String -NotMatch "cmapss_engine_cycles|sdr_engine_jasc_code|sdr_jasc_chapter"

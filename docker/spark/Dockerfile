FROM apache/spark:3.5.9-scala2.12-java17-python3-r-ubuntu
USER root
RUN pip install --no-cache-dir \
    numpy==2.2.6 pandas==2.2.3 pyarrow==17.0.0 \
    matplotlib==3.9.2 h5py==3.12.1 neo4j==5.26.0 pytest==8.3.3
USER spark

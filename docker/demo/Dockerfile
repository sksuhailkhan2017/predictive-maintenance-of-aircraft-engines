FROM pm-spark:3.5.9
USER root
RUN pip install --no-cache-dir streamlit==1.39.0
USER spark
WORKDIR /opt/project
CMD ["streamlit", "run", "/opt/project/src/app/demo.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true", "--browser.gatherUsageStats=false", "--client.toolbarMode=viewer"]

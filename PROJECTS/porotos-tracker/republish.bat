@echo off
set GSUTIL=C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\google-cloud-sdk\bin\gsutil.cmd
set FILE=C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\porotos-tracker\porotos-tracker.html
set GCS_PATH=nazareno-tools/porotos-tracker/porotos-tracker.html

"%GSUTIL%" -h "Content-Type:text/html" cp "%FILE%" "gs://meli-bi-data-tmp/%GCS_PATH%"
"%GSUTIL%" acl ch -u AllUsers:R "gs://meli-bi-data-tmp/%GCS_PATH%"

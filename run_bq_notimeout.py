import subprocess, sys
bq = r"C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\google-cloud-sdk\bin\bq.cmd"
with open(r"C:\Users\nrapisardi\CLAUDE TOOLS\bq_query.sql", 'r', encoding='utf-8-sig') as f:
    sql = f.read()
proc = subprocess.Popen(
    [bq, 'query', '--use_legacy_sql=false', '--format=json', '--max_rows=200', '--project_id=meli-bi-data', '--label=origin:bigquery-meli'],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True
)
stdout, stderr = proc.communicate(input=sql.encode('utf-8'))
print(stdout.decode('utf-8', errors='replace')[:8000])
if stderr: print("STDERR:", stderr.decode('utf-8', errors='replace')[:3000], file=sys.stderr)
sys.exit(proc.returncode)

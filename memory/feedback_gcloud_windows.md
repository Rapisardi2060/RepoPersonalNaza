---
name: feedback_gcloud_windows
description: Workaround para gsutil en Windows — usar gcloud storage cp del SDK local en TOOLS/
type: feedback
---

El `gsutil` del PATH del sistema falla en Windows con "Permission denied" al leer su propio archivo VERSION (instalado en `Program Files`).

**Why:** El SDK de sistema en `C:/Program Files (x86)/Google/Cloud SDK/` tiene permisos insuficientes para el usuario en Windows.

**How to apply:** Para cualquier operación de GCS (upload, download, listar), usar siempre el SDK local:

```bash
# Subir archivo
cd "C:/Users/nrapisardi/CLAUDE TOOLS/TOOLS/google-cloud-sdk/bin"
./gcloud storage cp <local_file> gs://meli-bi-data-tmp/<path>

# Hacer público
./gcloud storage objects update gs://meli-bi-data-tmp/<path> --add-acl-grant=entity=AllUsers,role=READER

# Listar
./gcloud storage ls gs://meli-bi-data-tmp/<path>/
```

NO usar `gsutil` directamente — usar `gcloud storage` del SDK local en `TOOLS/`.

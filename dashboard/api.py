"""No patient inputs, prediction routes, database writes or outbound requests."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dashboard.evidence import load_evidence

STATIC=Path(__file__).parent/'static'
app=FastAPI(title='SafetyLens Research Evidence API',version='1.0.0',description='Archived aggregate evidence only. Not a clinical decision tool.')
app.mount('/assets',StaticFiles(directory=STATIC),name='assets')

@app.get('/',include_in_schema=False)
def dashboard():
    return FileResponse(STATIC/'index.html')

@app.get('/health')
def health():
    load_evidence()
    return {'status':'ok','scope':'aggregate research only'}

@app.get('/api/v1/evidence')
def evidence():
    return load_evidence()

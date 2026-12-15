"""No patient inputs, prediction routes, database writes or outbound requests."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from dashboard.evidence import load_evidence
from dashboard.report import markdown_report
import json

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

@app.get('/api/v1/export/json')
def export_json():
    return Response(json.dumps(load_evidence(),indent=2)+'\n',media_type='application/json',headers={'Content-Disposition':'attachment; filename="safetylens-evidence.json"'})

@app.get('/api/v1/export/markdown')
def export_markdown():
    return Response(markdown_report(load_evidence()),media_type='text/markdown',headers={'Content-Disposition':'attachment; filename="safetylens-research-report.md"'})

@app.get('/favicon.ico',include_in_schema=False)
def favicon():
    return FileResponse(STATIC/'favicon.svg',media_type='image/svg+xml')

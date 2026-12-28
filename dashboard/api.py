"""No patient inputs, prediction routes, database writes or outbound requests."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from dashboard.monitoring import ObserveRequests, checked_evidence, metrics
from dashboard.report import markdown_report
import json

STATIC=Path(__file__).parent/'static'
app=FastAPI(title='SafetyLens Research Evidence API',version='1.0.0',description='Archived aggregate evidence only. Not a clinical decision tool.')
app.add_middleware(ObserveRequests)
app.add_api_route('/metrics', metrics, methods=['GET'], include_in_schema=False)
app.mount('/assets',StaticFiles(directory=STATIC),name='assets')

@app.get('/',include_in_schema=False)
def dashboard():
    return FileResponse(STATIC/'index.html')

@app.get('/health')
def health():
    checked_evidence()
    return {'status':'ok','scope':'aggregate research only'}

@app.get('/api/v1/evidence')
def evidence():
    return checked_evidence()

@app.get('/api/v1/export/json')
def export_json():
    return Response(json.dumps(checked_evidence(),indent=2)+'\n',media_type='application/json',headers={'Content-Disposition':'attachment; filename="safetylens-evidence.json"'})

@app.get('/api/v1/export/markdown')
def export_markdown():
    return Response(markdown_report(checked_evidence()),media_type='text/markdown',headers={'Content-Disposition':'attachment; filename="safetylens-research-report.md"'})

@app.get('/favicon.ico',include_in_schema=False)
def favicon():
    return FileResponse(STATIC/'favicon.svg',media_type='image/svg+xml')

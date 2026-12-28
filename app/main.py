from contextlib import asynccontextmanager
from pathlib import Path
import json
import logging
import os
import threading
import time
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
import psycopg
if __package__:
    from .public_data import validate_public
    from .surveys import validate_surveys
else:
    from public_data import validate_public
    from surveys import validate_surveys

STATIC=Path(__file__).parent/'static'
cache={'value':None,'until':0.0}
survey_cache={'value':None,'until':0.0}
cache_lock=threading.Lock()
rate_lock=threading.Lock()
rate={}

def connect():
    password=Path('/run/secrets/reader_password').read_text().strip()
    return psycopg.connect(host='db',dbname='istea',user='istea_reader',password=password,
        connect_timeout=5,options='-c statement_timeout=3000 -c default_transaction_read_only=on')

def dataset():
    with cache_lock:
        if cache['until']>time.monotonic(): return cache['value']
        with connect() as conn:
            row=conn.execute('SELECT document FROM published.dashboard WHERE id=1').fetchone()
        if row is None: raise RuntimeError('Missing snapshot')
        validate_public(row[0])
        cache.update(value=row[0],until=time.monotonic()+60)
        return cache['value']

def survey_dataset():
    with cache_lock:
        if survey_cache['until']>time.monotonic():return survey_cache['value']
        with connect() as conn:
            row=conn.execute('SELECT document FROM published.surveys WHERE id=1').fetchone()
        if row is None:raise RuntimeError('Missing survey snapshot')
        validate_surveys(row[0])
        survey_cache.update(value=row[0],until=time.monotonic()+60)
        return survey_cache['value']

@asynccontextmanager
async def lifespan(app):
    # Fail closed when the database or published snapshot is unavailable.
    dataset()
    yield

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)

@app.middleware('http')
async def protect(request:Request,call_next):
    headers={
        'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
        'X-Frame-Options':'DENY','Permissions-Policy':'camera=(), microphone=(), geolocation=()',
        'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
    }
    if request.method not in ('GET','HEAD'):
        return Response(status_code=405,headers={**headers,'Allow':'GET, HEAD'})
    if request.url.path != '/healthz':
        key=request.headers.get('x-forwarded-for',request.client.host if request.client else 'unknown').split(',')[0].strip()[:64]
        now=int(time.monotonic()//60)
        with rate_lock:
            if len(rate)>4096: rate.clear()
            window,n=rate.get(key,(now,0))
            n=n+1 if window==now else 1
            rate[key]=(now,n)
        if n>180: return Response(status_code=429,headers={**headers,'Retry-After':'60'})
    try: response=await call_next(request)
    except Exception:
        logging.error('Request failed; sensitive details suppressed')
        response=JSONResponse({'detail':'Servicio temporalmente no disponible'},status_code=503)
    for k,v in headers.items(): response.headers[k]=v
    return response

@app.api_route('/healthz',methods=['GET','HEAD'],include_in_schema=False)
def health():
    try:
        with connect() as conn: conn.execute('SELECT 1')
        return {'status':'ok'}
    except Exception: return JSONResponse({'status':'unavailable'},status_code=503)

@app.api_route('/api/stats',methods=['GET','HEAD'])
def stats():
    return JSONResponse(dataset(),headers={'Cache-Control':'public, max-age=60'})

@app.api_route('/api/data-quality',methods=['GET','HEAD'])
def data_quality():
    return JSONResponse(validate_public(dataset()),headers={'Cache-Control':'public, max-age=60'})

@app.api_route('/api/surveys',methods=['GET','HEAD'])
def survey_stats():
    return JSONResponse(survey_dataset(),headers={'Cache-Control':'public, max-age=60'})

@app.api_route('/',methods=['GET','HEAD'])
def index(): return FileResponse(STATIC/'index.html',headers={'Cache-Control':'no-cache'})

@app.api_route('/assets/{name}',methods=['GET','HEAD'])
def asset(name:str):
    if name not in {'app.js','data.mjs','style.css','istea-logo.svg','alejandro.png',
                    'release.json','data-dictionary.md','data-changelog.md','surveys.mjs'}: return Response(status_code=404)
    return FileResponse(STATIC/name,headers={'Cache-Control':'public, max-age=3600'})

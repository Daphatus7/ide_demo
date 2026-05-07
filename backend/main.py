"""
Maribyrnong Flood Watch — FastAPI backend (server mode)
Receives sensor data via POST /update from the local reader script.
Serves the data via GET /data and serves the frontend via GET /.
"""

import os
import threading
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

FRONTEND_HTML = os.path.join(
    os.path.dirname(__file__), '..', 'frontend', 'maribyrnong-flood-watch.html'
)

_state: dict[str, float | str | None] = {
    'level': None,
    'updated_at': None,
    'error': None,
}
_lock = threading.Lock()


app = FastAPI(title='Maribyrnong Flood Watch')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['GET', 'POST'],
    allow_headers=['*'],
)


class SensorUpdate(BaseModel):
    level: float
    error: str | None = None


@app.post('/update')
async def post_update(update: SensorUpdate):
    with _lock:
        _state['level'] = update.level
        _state['updated_at'] = time.time()
        _state['error'] = update.error
    return {'ok': True}


@app.get('/', response_class=FileResponse, include_in_schema=False)
async def index():
    return FileResponse(FRONTEND_HTML, media_type='text/html')


@app.get('/data')
async def get_data():
    with _lock:
        snapshot = dict(_state)
    return JSONResponse(snapshot)
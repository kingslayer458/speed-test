#! /bin/bash

python3 -m venv venv
. venv/bin/activate
pip install fastapi uvicorn jinja2 requests
uvicorn main:app --host 0.0.0.0 --port 8000

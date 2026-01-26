from fastapi import FastAPI, Request, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import socket
import time
import requests
import os
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
templates = Jinja2Templates(directory="templates")

def tcp_ping(host="8.8.8.8", port=53, count=5):
    """
    Measures TCP latency to a target host.
    """
    latencies = []
    for _ in range(count):
        start = time.time()
        try:
            socket.create_connection((host, port), timeout=2).close()
            latencies.append((time.time() - start) * 1000)
        except (socket.timeout, OSError):
            pass
    return latencies

def download_speed():
    """
    Test download speed using Cloudflare.
    Uses blocking 'requests' library.
    """
    url = "https://speed.cloudflare.com/__down?bytes=25000000"  # 25MB
    start = time.time()
    size = 0
    
    try:
        with requests.get(url, stream=True, timeout=15) as r:
            r.raise_for_status()
            for chunk in r.iter_content(8192):
                size += len(chunk)
                if time.time() - start > 10:
                    break
        
        duration = time.time() - start
        if duration == 0: return 0
        

        mbps = (size * 8) / (duration * 1_000_000)
        return round(mbps, 2)
    except requests.RequestException as e:
        print(f"Download test error: {e}")
        return 0

def upload_speed():
    """
    Test upload speed using Cloudflare.
    Uses blocking 'requests' library.
    """
    url = "https://speed.cloudflare.com/__up"
    data = os.urandom(5 * 1024 * 1024)  # 5MB
    start = time.time()
    
    try:
        response = requests.post(url, data=data, timeout=30)
        response.raise_for_status()
        duration = time.time() - start
        
        if duration == 0: return 0

        mbps = (len(data) * 8) / (duration * 1_000_000)
        return round(mbps, 2)
    except requests.RequestException as e:
        print(f"Upload test error: {e}")
        return 0



@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/test")
def test():
    latencies = tcp_ping()
    
    if not latencies:
        raise HTTPException(status_code=503, detail="Could not measure latency")
    
    latency_avg = round(sum(latencies) / len(latencies), 2)
    
    jitter = 0
    if len(latencies) > 1:
        jitter = round(
            sum(abs(latencies[i] - latencies[i - 1]) for i in range(1, len(latencies)))
            / (len(latencies) - 1),
            2
        )
    
    return {
        "latency": latency_avg,
        "jitter": jitter,
        "download": download_speed(),
        "upload": upload_speed()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
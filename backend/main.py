import asyncio, random
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

MODE = "5g"
LATENCY = {"4g": (0.150, 0.050), "5g": (0.020, 0.010), "6g": (0.005, 0.002)}

clients = []

@app.post("/mode/{m}")
async def set_mode(m: str):
    global MODE
    if m not in LATENCY:
        return {"error": "Use 4g / 5g / 6g"}
    MODE = m
    return {"mode": MODE}

@app.get("/mode")
async def get_mode():
    return {"mode": MODE}

@app.websocket("/ws")
async def ws(ws: WebSocket):
    await ws.accept()
    clients.append(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        clients.remove(ws)

async def simulate():
    idc = 0
    while True:
        idc += 1
        payload = {
            "id": idc,
            "traffic": random.randint(0, 30),
            "pollution": round(random.uniform(20, 200), 2)
        }

        mean, jitter = LATENCY[MODE]
        latency = max(0, random.gauss(mean, jitter))
        await asyncio.sleep(latency)

        action = "NO ACTION"
        if payload["traffic"] > 20: action = "REROUTE"
        if payload["pollution"] > 150: action = "ALERT"

        msg = {
            "mode": MODE,
            "latency_ms": round(latency * 1000, 1),
            "sensor": payload,
            "decision": action
        }

        for c in clients:
            try:
                await c.send_json(msg)
            except:
                pass

        await asyncio.sleep(1)

@app.on_event("startup")
async def startup():
    asyncio.create_task(simulate())

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000)

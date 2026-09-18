import asyncio
import json
import logging
from panoramisk import Manager
from websockets.server import serve
from datetime import datetime
import os
from dotenv import load_dotenv

# Load env
load_dotenv('../../.env')

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

AMI_HOST = os.getenv('AMI_HOST', '127.0.0.1')
AMI_PORT = int(os.getenv('AMI_PORT', 5038))
AMI_USER = os.getenv('AMI_USER', 'api-user')
AMI_SECRET = os.getenv('AMI_SECRET', '')
WS_HOST = os.getenv('WS_HOST', '0.0.0.0')
WS_PORT = int(os.getenv('WS_PORT', 8765))

# Extensions Map
EXTENSION_MAP = {
    '201': os.getenv('PKM_01_NAME', 'Puskesmas Alas'),
    '202': os.getenv('PKM_02_NAME', 'Puskesmas Alas Barat'),
    '203': os.getenv('PKM_03_NAME', 'Puskesmas Buer'),
    '204': os.getenv('PKM_04_NAME', 'Puskesmas Utan'),
    '205': os.getenv('PKM_05_NAME', 'Puskesmas Rhee'),
    '206': os.getenv('PKM_06_NAME', 'Puskesmas Batulanteh'),
    '207': os.getenv('PKM_07_NAME', 'Puskesmas Moyo Hilir'),
    '208': os.getenv('PKM_08_NAME', 'Puskesmas Moyo Utara'),
    '209': os.getenv('PKM_09_NAME', 'Puskesmas Lape'),
    '210': os.getenv('PKM_10_NAME', 'Puskesmas Lopok'),
}

call_state = {ext: 'idle' for ext in EXTENSION_MAP}
daily_stats = {ext: {'total': 0, 'answered': 0, 'missed': 0} for ext in EXTENSION_MAP}
active_channels = {}
connected_clients = set()

async def broadcast(data):
    if not connected_clients:
        return
    msg = json.dumps(data)
    for ws in connected_clients.copy():
        try:
            await ws.send(msg)
        except Exception as e:
            logger.error(f"Failed to send WS message: {e}")
            connected_clients.discard(ws)

def get_full_state():
    puskesmas_data = []
    for ext, name in EXTENSION_MAP.items():
        puskesmas_data.append({
            'ext': ext,
            'name': name,
            'status': call_state[ext],
            'total': daily_stats[ext]['total'],
            'answered': daily_stats[ext]['answered'],
            'missed': daily_stats[ext]['missed'],
        })
    return {
        'type': 'full_state',
        'timestamp': datetime.now().isoformat(),
        'puskesmas': puskesmas_data,
        'summary': {
            'active_calls': sum(1 for s in call_state.values() if s == 'oncall'),
            'total_today': sum(d['total'] for d in daily_stats.values()),
            'answered_today': sum(d['answered'] for d in daily_stats.values()),
            'missed_today': sum(d['missed'] for d in daily_stats.values()),
        }
    }

# AMI Event Handlers
manager = Manager(host=AMI_HOST, port=AMI_PORT, username=AMI_USER, secret=AMI_SECRET)

@manager.register_event('Newchannel')
async def on_ringing(mgr, msg):
    ext = msg.get('Exten', '')
    if ext in EXTENSION_MAP:
        call_state[ext] = 'ringing'
        active_channels[msg.Channel] = ext
        logger.info(f"[{ext}] RINGING - Caller: {msg.get('CallerIDNum')}")
        await broadcast({
            'type': 'status_change',
            'ext': ext,
            'name': EXTENSION_MAP[ext],
            'status': 'ringing',
            'caller': msg.get('CallerIDNum', 'Unknown'),
            'timestamp': datetime.now().isoformat()
        })

@manager.register_event('Bridge')
async def on_answered(mgr, msg):
    for ch in [msg.get('Channel1', ''), msg.get('Channel2', '')]:
        ext = active_channels.get(ch)
        if ext:
            call_state[ext] = 'oncall'
            logger.info(f"[{ext}] ON CALL")
            await broadcast({
                'type': 'status_change',
                'ext': ext,
                'name': EXTENSION_MAP[ext],
                'status': 'oncall',
                'timestamp': datetime.now().isoformat()
            })

@manager.register_event('Hangup')
async def on_hangup(mgr, msg):
    ext = active_channels.pop(msg.Channel, None)
    if ext:
        was_oncall = call_state[ext] == 'oncall'
        call_state[ext] = 'idle'
        daily_stats[ext]['total'] += 1
        if was_oncall:
            daily_stats[ext]['answered'] += 1
            logger.info(f"[{ext}] HANGUP - ANSWERED")
        else:
            daily_stats[ext]['missed'] += 1
            logger.info(f"[{ext}] HANGUP - MISSED")
        await broadcast(get_full_state())

async def ws_handler(websocket):
    logger.info("New WebSocket client connected")
    connected_clients.add(websocket)
    try:
        await websocket.send(json.dumps(get_full_state()))
        async for _ in websocket:
            pass
    except Exception as e:
        logger.error(f"WS Error: {e}")
    finally:
        connected_clients.discard(websocket)
        logger.info("WebSocket client disconnected")

async def main():
    try:
        await manager.connect()
        logger.info(f"AMI connected to {AMI_HOST}:{AMI_PORT}")
    except Exception as e:
        logger.error(f"Failed to connect to AMI: {e}")
        return

    async with serve(ws_handler, WS_HOST, WS_PORT):
        logger.info(f"WebSocket server started on ws://{WS_HOST}:{WS_PORT}")
        await asyncio.Future()

if __name__ == '__main__':
    asyncio.run(main())

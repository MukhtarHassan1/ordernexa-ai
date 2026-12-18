#!/usr/bin/env python3
"""DEVELOPMENT-ONLY allowlisted HTTP reverse gateway for a temporary HTTPS tunnel.

Public callers must not reach the full local operator console / transaction API.
This proxy forwards only authorized voice tool/event routes to loopback.
Do not use as an internet production reverse proxy.
"""
from __future__ import annotations
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

HOST = '127.0.0.1'
PORT = int(os.environ.get('VOICE_GATEWAY_PORT','8765'))
BACKEND = 'http://127.0.0.1:8000'
ALLOWED = {
    ('POST','/api/v1/automation/voice/change-request'),
    ('POST','/api/v1/voice/studio/action-request'),
    ('POST','/api/v1/voice/studio/status-lookup'),
    ('GET','/api/v1/voice/studio/availability'),
    ('POST','/api/v1/voice/studio/book'),
    ('POST','/api/v1/voice/studio/vapi/events'),
}
TXN_PATH = re.compile(r'^/api/v1/automation/voice/status/TXN-[0-9]{4}-[0-9]{6}$')

class Handler(BaseHTTPRequestHandler):
    server_version = 'OrderNexaVoiceGateway/1.0'
    def log_message(self, format, *args):
        # Do not log URLs, request headers, caller identifiers or payloads.
        pass
    def do_GET(self):self.forward('GET')
    def do_POST(self):self.forward('POST')
    def do_PUT(self):self.reject(405)
    def do_PATCH(self):self.reject(405)
    def do_DELETE(self):self.reject(405)
    def reject(self, code):
        self.send_response(code)
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(b'{"detail":"Not available"}')
    def forward(self, method):
        # Query strings are NOT accepted: keeps accidental operator/API exposure impossible.
        if self.path.find('?') != -1 or not ((method,self.path) in ALLOWED or (method=='GET' and TXN_PATH.fullmatch(self.path))):
            return self.reject(404)
        secret = self.headers.get('X-OrderNexa-Voice-Secret','')
        if not secret or len(secret)>200:
            return self.reject(403)
        size = self.headers.get('Content-Length','0')
        try: count=int(size)
        except ValueError:return self.reject(400)
        if count<0 or count>750000:return self.reject(413)
        body=self.rfile.read(count) if method=='POST' else None
        headers={'X-OrderNexa-Voice-Secret':secret, 'Content-Type':'application/json'}
        try:
            req=Request(BACKEND+self.path,data=body,method=method,headers=headers)
            with urlopen(req,timeout=25) as upstream:
                output=upstream.read(750001); code=upstream.status
        except HTTPError as exc:
            code=exc.code; output=exc.read(750001)
        except (URLError,TimeoutError):
            return self.reject(502)
        if len(output)>750000:
            return self.reject(502)
        self.send_response(code)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(output)

if __name__=='__main__':
    print(f'Voice-only development gateway at http://{HOST}:{PORT}; ONLY voice tool/event paths allowed')
    ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()

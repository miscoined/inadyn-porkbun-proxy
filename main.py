#!/usr/bin/env python3
"""
A tiny HTTP service which intercepts DDNS GET requests from inadyn and forwards them to the Porkbun domain name registrar.

Reads the Porkbun API key from the username field, and a Porkbun secret key from the password field.
Expects a GET request with an "ip" and "host" parameter.
"""

import socketserver
import ssl
import json
import urllib.request
from urllib.parse import urlsplit, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
from base64 import b64decode

PORT = 8282
CERT_PATH = "cert.pem"
KEY_PATH = "key.pem"
PORKBUN_SET_URL = "https://api.porkbun.com/api/json/v3/dns/editByNameType/{domain}/A/{subdomain}"

def update_porkbun(ip: str, domain: str, api_key: str, secret: str):
    subdomain, domain, tld = domain.rsplit(".", maxsplit=3)
    url = PORKBUN_SET_URL.format(domain=domain + "." + tld, subdomain=subdomain)
    body = json.dumps({"secretapikey": secret, "apikey": api_key, "content": ip})
    with urllib.request.urlopen(url, body.encode()) as f:
        print(f.read().decode('utf-8'))
    

class ForwardingDDNSRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"good")
        api_key, secret = b64decode(self.headers["authorization"].removeprefix("Basic ")).decode().split(":")
        query = parse_qs(urlsplit(self.path).query)
        update_porkbun(ip=query["ip"][0], domain=query["host"][0], api_key=api_key, secret=secret)


if __name__ == "__main__":
    with socketserver.TCPServer(("0.0.0.0", PORT), ForwardingDDNSRequestHandler) as httpd:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(CERT_PATH, KEY_PATH)
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
        httpd.serve_forever()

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
from urllib.error import HTTPError
from argparse import ArgumentParser
from urllib.parse import urlsplit, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
from base64 import b64decode

PORKBUN_SET_URL = "https://api.porkbun.com/api/json/v3/dns/editByNameType/{domain}/A/{subdomain}"
PORKBUN_GET_URL = "https://api.porkbun.com/api/json/v3/dns/retrieveByNameType/{domain}/A/{subdomain}"


def porkbun_request(url_format: str, domain: str, data: dict[str, str]):
    subdomain, domain, tld = domain.rsplit(".", maxsplit=3)
    url = url_format.format(domain=domain + "." + tld, subdomain=subdomain)
    try:
        with urllib.request.urlopen(url, json.dumps(data).encode()) as f:
            resp = json.loads(f.read())
            print(url, resp)
            return resp
    except HTTPError as e:
        print(e.url, e.code, e.reason)


def update_porkbun(ip: str, domain: str, api_key: str, secret: str):
    data = {"secretapikey": secret, "apikey": api_key}
    if porkbun_request(PORKBUN_GET_URL, domain, data)["records"][0]["content"] == ip:
        return False
    data["content"] = ip
    porkbun_request(PORKBUN_SET_URL, domain, data)
    return True


class ForwardingDDNSRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        api_key, secret = b64decode(self.headers["authorization"].removeprefix("Basic ")).decode().split(":")
        query = parse_qs(urlsplit(self.path).query)
        did_update = update_porkbun(ip=query["ip"][0], domain=query["host"][0], api_key=api_key, secret=secret)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"good" if did_update else b"nochg")


if __name__ == "__main__":
    argparse = ArgumentParser()
    argparse.add_argument("-c", "--cert", default="cert.pem")
    argparse.add_argument("-k", "--key", default="key.pem")
    argparse.add_argument("-p", "--port", default=8282)
    args = argparse.parse_args()
    with socketserver.TCPServer(("0.0.0.0", args.port), ForwardingDDNSRequestHandler) as httpd:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certfile=args.cert, keyfile=args.key)
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
        print(f"Proxy starting: listening on port {args.port}")
        httpd.serve_forever()

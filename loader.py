# file: loader.py
# serves page + auto-sends etaHEN then FTP after exploit lands
# usage: python loader.py --ip <ps5-ip>

import socket, threading, urllib.request
import http.server, socketserver, os, time, argparse

PORT     = 8080
ELF_PORT = 9021
ETAHEN   = 'etaHEN.elf'
FTP_ELF  = 'payloads/ftp/ftp.elf'
ETAHEN_URL = 'https://github.com/LightningMods/etaHEN/releases/latest/download/etaHEN.elf'

sent = False

class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin','*')
        self.send_header('Cache-Control','no-cache')
        super().end_headers()
    def do_GET(self):
        global sent
        if self.path == '/ready' and not sent:
            sent = True
            self.send_response(200)
            self.end_headers()
            threading.Thread(
                target=send_payloads,
                args=(args.ip,),
                daemon=True
            ).start()
            return
        super().do_GET()
    def log_message(self,fmt,*a):
        print(f'[http] {self.address_string()} {fmt%a}')

def download_hen():
    if os.path.exists(ETAHEN): return True
    print('[*] downloading etaHEN...')
    try:
        urllib.request.urlretrieve(ETAHEN_URL, ETAHEN)
        print('[+] etaHEN ready')
        return True
    except Exception as e:
        print(f'[-] {e}'); return False

def send_elf(ip, port, path):
    data = open(path,'rb').read()
    print(f'[*] sending {path} → {ip}:{port}')
    # wait for elfldr
    for _ in range(30):
        try:
            s = socket.socket()
            s.settimeout(2)
            s.connect((ip,port))
            s.close()
            break
        except: time.sleep(1)
    with socket.socket() as s:
        s.connect((ip,port))
        total=0
        while total < len(data):
            n = s.send(data[total:total+4096])
            if not n: break
            total+=n
            print(f'\r[*] {total}/{len(data)}',end='',flush=True)
    print(f'\n[+] {path} sent')

def send_payloads(ip):
    # 1. send etaHEN
    send_elf(ip, ELF_PORT, ETAHEN)
    print('[*] waiting for etaHEN to load...')
    time.sleep(8)

    # 2. send FTP server
    if os.path.exists(FTP_ELF):
        send_elf(ip, ELF_PORT, FTP_ELF)
        print('[+] FTP server loaded on :1337')
        print(f'[+] connect: FileZilla → {ip}:1337')
    else:
        print(f'[-] {FTP_ELF} not found — build it first')

    print('[+] ALL DONE')

def get_ip():
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try: s.connect(('10.255.255.255',1)); return s.getsockname()[0]
    except: return '127.0.0.1'
    finally: s.close()

parser = argparse.ArgumentParser()
parser.add_argument('--ip', required=True)
args = parser.parse_args()

download_hen()
os.chdir(os.path.dirname(os.path.abspath(__file__)))
print(f'[*] PS5 browser → http://{get_ip()}:{PORT}/')
print('[*] auto-sends etaHEN + FTP when exploit lands')
with socketserver.TCPServer(('',PORT),Handler) as s:
    s.serve_forever()

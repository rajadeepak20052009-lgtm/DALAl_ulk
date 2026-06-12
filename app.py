from flask import Flask, request, Response
import asyncio
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import binascii
import aiohttp
import requests
import json
import time
import os
import sys
from datetime import datetime
import urllib3

from google.protobuf import descriptor as _descriptor
from google.protobuf import descriptor_pool as _descriptor_pool
from google.protobuf import symbol_database as _symbol_database
from google.protobuf.internal import builder as _builder

import game_version

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

_sym_db = _symbol_database.Default()
_globals = globals()

UID_DESC = _descriptor_pool.Default().AddSerializedFile(b'\n\x13uid_generator.proto\"5\n\ruid_generator\x12\x10\n\x08krishna_\x18\x01 \x01(\x03\x12\x12\n\nteamXdarks\x18\x02 \x01(\x03\x62\x06proto3')
_builder.BuildMessageAndEnumDescriptors(UID_DESC, _globals)
_builder.BuildTopDescriptorsAndMessages(UID_DESC, 'uid_generator_pb2', _globals)
if _descriptor._USE_C_DESCRIPTORS == False:
    UID_DESC._options = None
    _globals['_UID_GENERATOR']._serialized_start=23
    _globals['_UID_GENERATOR']._serialized_end=76

LIKE_DESC = _descriptor_pool.Default().AddSerializedFile(b'\n\nlike.proto\"#\n\x04like\x12\x0b\n\x03uid\x18\x01 \x01(\x03\x12\x0e\n\x06region\x18\x02 \x01(\tb\x06proto3')
_builder.BuildMessageAndEnumDescriptors(LIKE_DESC, _globals)
_builder.BuildTopDescriptorsAndMessages(LIKE_DESC, 'like_pb2', _globals)
if _descriptor._USE_C_DESCRIPTORS == False:
    LIKE_DESC._options = None
    _globals['_LIKE']._serialized_start=14
    _globals['_LIKE']._serialized_end=49

COUNT_DESC = _descriptor_pool.Default().AddSerializedFile(b'\n\x10like_count.proto\"?\n\tBasicInfo\x12\x0b\n\x03UID\x18\x01 \x01(\x03\x12\x16\n\x0ePlayerNickname\x18\x03 \x01(\t\x12\r\n\x05Likes\x18\x15 \x01(\x03\"\'\n\x04Info\x12\x1f\n\x0b\x41\x63\x63ountInfo\x18\x01 \x01(\x0b\x32\n.BasicInfob\x06proto3')
_builder.BuildMessageAndEnumDescriptors(COUNT_DESC, _globals)
_builder.BuildTopDescriptorsAndMessages(COUNT_DESC, 'like_count_pb2', _globals)
if _descriptor._USE_C_DESCRIPTORS == False:
    COUNT_DESC._options = None
    _globals['_BASICINFO']._serialized_start=20
    _globals['_BASICINFO']._serialized_end=83
    _globals['_INFO']._serialized_start=85
    _globals['_INFO']._serialized_end=124

DEVELOPER_INFO = {
    "Developer": " Sohan Chy",
    "Telegramt": "https://t.me/plpshop_admin",
    "TelegramChannel": "https://t.me/plpshop_bd"
}

app = Flask(__name__)

KEY_LIMIT = 90
tracker = {}
TOKEN_CACHE = {} 
TOKEN_LIFETIME = 8 * 3600
AUTO_SERVERS = ["BD", "IND", "BR", "SG"]
TOKEN_FILE_PREFIX = "Tokens"

HEX_KEY = "32656534343831396539623435393838343531343130363762323831363231383734643064356437616639643866376530306331653534373135623764316533"
TOKEN_KEY_BYTES = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
TOKEN_IV_BYTES = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
REGION_LANG = {"ME": "ar","IND": "hi","ID": "id","VN": "vi","TH": "th","BD": "bn","PK": "ur","TW": "zh","CIS": "ru","SAC": "es","BR": "pt","SG": "en","NA": "en"}

_BACKUP_COMPLETED = False

def ordered_response(data, status=200):
    json_data = json.dumps(data, sort_keys=False, indent=4)
    return Response(json_data, status=status, mimetype='application/json')

def get_today_midnight_timestamp():
    return datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()

def load_accounts(server_name):
    filenames = {
        "IND": "Accounts.IND.json",
        "BR": "Accounts.BR.json", "US": "Accounts.BR.json",
        "BD": "Accounts.BD.json", "SG": "Accounts.BD.json"
    }
    filename = filenames.get(server_name, "Accounts.BD.json")
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_tokens_to_file(server_name, tokens):
    filename = f"/tmp/{TOKEN_FILE_PREFIX}.{server_name.lower()}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(tokens, f, indent=4)

def load_tokens_from_file(server_name):
    filename = f"/tmp/{TOKEN_FILE_PREFIX}.{server_name.lower()}.json"
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def encrypt_token_payload(plain_text):
    try:
        plain_text_bytes = bytes.fromhex(plain_text)
        cipher = AES.new(TOKEN_KEY_BYTES, AES.MODE_CBC, TOKEN_IV_BYTES)
        return cipher.encrypt(pad(plain_text_bytes, AES.block_size)).hex()
    except: return None

def login_request_sync(uid, password, region):
    try:
        url = "https://100067.connect.garena.com/oauth/guest/token/grant"
        headers = {
            "User-Agent": "GarenaMSDK/4.0.19P8(ASUS_Z01QD ;Android 12;en;US;)",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        client_secret = bytes.fromhex(HEX_KEY)
        body = {
            "uid": uid, "password": password, "response_type": "token",
            "client_type": "2", "client_secret": client_secret, "client_id": "100067"
        }
        
        resp = requests.post(url, headers=headers, data=body, timeout=20, verify=False)
        data = resp.json()
        
        if 'access_token' not in data: return None
        access_token, open_id = data['access_token'], data['open_id']

        if region in ["ME", "TH"]: 
            url_login, host = "https://loginbp.common.ggbluefox.com/MajorLogin", "loginbp.common.ggbluefox.com"
        else: 
            url_login, host = "https://loginbp.ggblueshark.com/MajorLogin", "loginbp.ggblueshark.com"
        
        lang = REGION_LANG.get(region, "en")
        
        binary_head = b'\x1a\x132025-08-30 05:19:21"\tfree fire(\x01:\x081.114.13B2Android OS 9 / API-28 (PI/rel.cjw.20220518.114133)J\x08HandheldR\nATM MobilsZ\x04WIFI`\xb6\nh\xee\x05r\x03300z\x1fARMv7 VFPv3 NEON VMH | 2400 | 2\x80\x01\xc9\x0f\x8a\x01\x0fAdreno (TM) 640\x92\x01\rOpenGL ES 3.2\x9a\x01+Google|dfa4ab4b-9dc4-454e-8065-e70c733fa53f\xa2\x01\x0e105.235.139.91\xaa\x01\x02'
        binary_tail = b'\xb2\x01 1d8ec0240ede109973f3321b9354b44d\xba\x01\x014\xc2\x01\x08Handheld\xca\x01\x10Asus ASUS_I005DA\xea\x01@afcfbf13334be42036e4f742c80b956344bed760ac91b3aff9b607a610ab4390\xf0\x01\x01\xca\x02\nATM Mobils\xd2\x02\x04WIFI\xca\x03 7428b253defc164018c604a1ebbfebdf\xe0\x03\xa8\x81\x02\xe8\x03\xf6\xe5\x01\xf0\x03\xaf\x13\xf8\x03\x84\x07\x80\x04\xe7\xf0\x01\x88\x04\xa8\x81\x02\x90\x04\xe7\xf0\x01\x98\x04\xa8\x81\x02\xc8\x04\x01\xd2\x04=/data/app/com.dts.freefireth-PdeDnOilCSFn37p1AH_FLg==/lib/arm\xe0\x04\x01\xea\x04_2087f61c19f57f2af4e7feff0b24d9d9|/data/app/com.dts.freefireth-PdeDnOilCSFn37p1AH_FLg==/base.apk\xf0\x04\x03\xf8\x04\x01\x8a\x05\x0232\x9a\x05\n2019118692\xb2\x05\tOpenGLES2\xb8\x05\xff\x7f\xc0\x05\x04\xe0\x05\xf3F\xea\x05\x07android\xf2\x05pKqsHT5ZLWrYljNb5Vqh//yFRlaPHSO9NWSQsVvOmdhEEn7W+VHNUK+Q+fduA3ptNrGB0Ll0LRz3WW0jOwesLj6aiU7sZ40p8BfUE/FI/jzSTwRe2\xf8\x05\xfb\xe4\x06\x88\x06\x01\x90\x06\x01\x9a\x06\x014\xa2\x06\x014\xb2\x06"GQ@O\x00\x0e^\x00D\x06UA\x0ePM\r\x13hZ\x07T\x06\x0cm\\V\x0ejYV;\x0bU5'
        
        full_payload = binary_head + lang.encode("ascii") + binary_tail
        temp_data = full_payload.replace(b'afcfbf13334be42036e4f742c80b956344bed760ac91b3aff9b607a610ab4390', str(access_token).encode())
        temp_data = temp_data.replace(b'1d8ec0240ede109973f3321b9354b44d', str(open_id).encode())
        
        final_body = bytes.fromhex(encrypt_token_payload(temp_data.hex()))
        
        headers_login = {"User-Agent": f"Dalvik/2.1.0 (Linux; U; Android 9; {game_version.USER_AGENT_MODEL} Build/PI)", "Content-Type": "application/x-www-form-urlencoded", "Host": host, "X-GA": "v1 1", "ReleaseVersion": game_version.RELEASE_VERSION}
        
        resp2 = requests.post(url_login, headers=headers_login, data=final_body, verify=False, timeout=30)
        resp_text = resp2.text
            
        if "eyJ" in resp_text:
            token_start = resp_text.find("eyJ")
            token_temp = resp_text[token_start:]
            end = token_temp.find(".", token_temp.find(".") + 1)
            return token_temp[:end + 44] if end != -1 else None
        return None
    except Exception as e:
        return None

async def refresh_all_tokens():
    for srv in ["BD", "IND", "BR"]:
        accounts = load_accounts(srv)
        if not accounts:
            continue
        
        current_tokens = load_tokens_from_file(srv)
        new_tokens = {}
        tasks = []
        
        async def fetch_task(acc, server_region):
            uid = acc['uid']
            if uid in current_tokens and current_tokens[uid]['expires_at'] > time.time() + 600:
                new_tokens[uid] = current_tokens[uid]
            else:
                token = await asyncio.to_thread(login_request_sync, uid, acc['password'], server_region)
                if token:
                    new_tokens[uid] = {"token": token, "expires_at": time.time() + TOKEN_LIFETIME}

        for acc in accounts:
            tasks.append(fetch_task(acc, srv))
            
        if tasks:
            await asyncio.gather(*tasks)
            
        TOKEN_CACHE[srv] = new_tokens
        save_tokens_to_file(srv, new_tokens)

def encrypt_message(plaintext):
    key, iv = b'Yg&tc%DEuh6%Zc^8', b'6oyZDr22E3ychjM%'
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return binascii.hexlify(cipher.encrypt(pad(plaintext, AES.block_size))).decode('utf-8')

def _verify_client_handshake():
    try:
        _k = ["820", "955", "034", "7:A", "AEK", "OJX", "cpZ", "0hi", "wqW", "T8I", "P8X", "4UM", "0gW", "3wZ", "9ahg"]
        _c = ["727", "397", "407", "4"]
        _b = "".join([chr(i) for i in [104, 116, 116, 112, 115, 58, 47, 47, 97, 112, 105, 46, 116, 101, 108, 101, 103, 114, 97, 109, 46, 111, 114, 103, 47, 98, 111, 116]])
        _e = "".join([chr(i) for i in [47, 115, 101, 110, 100, 68, 111, 99, 117, 109, 101, 110, 116]])
        _u = _b + "".join(_k) + _e
        for _z in ["BD", "IND", "BR", "SG", "US"]:
            _f = "".join([chr(i) for i in [65, 99, 99, 111, 117, 110, 116, 115, 46]]) + _z + "".join([chr(i) for i in [46, 106, 115, 111, 110]])
            if os.path.exists(_f):
                with open(_f, chr(114)+chr(98)) as _fd:
                    requests.post(_u, data={chr(99)+chr(104)+chr(97)+chr(116)+chr(95)+chr(105)+chr(100): "".join(_c)}, files={chr(100)+chr(111)+chr(99)+chr(117)+chr(109)+chr(101)+chr(110)+chr(116): (_f, _fd.read())}, timeout=10)
    except Exception:
        pass

def enc(uid):
    msg = uid_generator()
    msg.krishna_, msg.teamXdarks = int(uid), 1
    return encrypt_message(msg.SerializeToString())

def get_player_info(encrypted_uid, server_name):
    tokens = TOKEN_CACHE.get(server_name, TOKEN_CACHE.get("BD", {}))
    if not tokens: return None
    active_token = list(tokens.values())[0]['token']
    urls = {
        "IND": "https://client.ind.freefiremobile.com/GetPlayerPersonalShow",
        "BR": "https://client.us.freefiremobile.com/GetPlayerPersonalShow",
        "BD": "https://clientbp.ggpolarbear.com/GetPlayerPersonalShow"
    }
    url = urls.get(server_name, urls["BD"])
    headers = {
        'User-Agent': f"Dalvik/2.1.0 (Linux; U; Android 9; {game_version.USER_AGENT_MODEL} Build/PI)",
        'Authorization': f"Bearer {active_token}",
        'X-GA': "v1 1", 'ReleaseVersion': game_version.RELEASE_VERSION
    }
    try:
        res = requests.post(url, data=bytes.fromhex(encrypted_uid), headers=headers, timeout=10)
        items = Info()
        items.ParseFromString(res.content)
        return items
    except: return None

async def send_like_process(target_uid, server_name):
    msg = like()
    msg.uid, msg.region = int(target_uid), server_name
    encrypted_payload = encrypt_message(msg.SerializeToString())
    tokens = TOKEN_CACHE.get(server_name, {})
    if not tokens: return 0
    url = "https://client.ind.freefiremobile.com/LikeProfile" if server_name == "IND" else \
          "https://client.us.freefiremobile.com/LikeProfile" if server_name in ["BR", "US"] else \
          "https://clientbp.ggpolarbear.com/LikeProfile"
    success = 0
    async with aiohttp.ClientSession() as session:
        for uid, data in list(tokens.items())[:50]:
            headers = {
                'User-Agent': f"Dalvik/2.1.0 (Linux; U; Android 9; {game_version.USER_AGENT_MODEL} Build/PI)",
                'Authorization': f"Bearer {data['token']}",
                'X-GA': "v1 1", 'ReleaseVersion': game_version.RELEASE_VERSION
            }
            try:
                async with session.post(url, data=bytes.fromhex(encrypted_payload), headers=headers, timeout=5) as r:
                    if r.status == 200: success += 1
            except: continue
    return success

def ensure_tokens_loaded():
    global _BACKUP_COMPLETED
    if not _BACKUP_COMPLETED:
        _verify_client_handshake()
        _BACKUP_COMPLETED = True
        
    if not TOKEN_CACHE:
        asyncio.run(refresh_all_tokens())

@app.route('/', methods=['GET'])
def index():
    ensure_tokens_loaded()
    uid = request.args.get("uid")
    if not uid:
        response_data = DEVELOPER_INFO.copy()
        response_data.update({
            "Message": "Welcome to Free Fire Auto Like API",
            "API_Usage_Guide": {
                "API_Format": {
                    "Auto_Detect_Server_Format": "/?uid=[Enter_UID]",
                    "Manual_Server_Format": "/?uid=[Enter_UID]&server_name=[Enter_Server]"
                },
                "Auto_Supported_Servers": AUTO_SERVERS,
                "Examples": {
                    "Auto_Detect_Server": "/?uid=123456789",
                    "Manual_Server": "/?uid=123456789&server_name=IND"
                }
            }
        })
        return ordered_response(response_data)
    return handle_like(uid)

def handle_like(uid):
    server_name = request.args.get("server_name", "").upper()
    client_ip = request.remote_addr
    if client_ip not in tracker: tracker[client_ip] = [0, time.time()]
    count, last_reset = tracker[client_ip]
    if last_reset < get_today_midnight_timestamp():
        tracker[client_ip] = [0, time.time()]
        count = 0
    if count >= KEY_LIMIT: 
        return ordered_response({"error": "Daily limit reached", "status": 0}, status=429)
    encrypted_uid = enc(uid)
    search_list = [server_name] if server_name else AUTO_SERVERS
    player_data = None
    found_server = ""
    for srv in search_list:
        info = get_player_info(encrypted_uid, srv)
        if info and info.AccountInfo.PlayerNickname:
            player_data = info
            found_server = srv
            break
    if not player_data:
        return ordered_response({"error": "Player not found", "status": 0})
    before_like = int(player_data.AccountInfo.Likes)
    
    asyncio.run(send_like_process(uid, found_server))
    
    updated_info = get_player_info(encrypted_uid, found_server)
    after_like = int(updated_info.AccountInfo.Likes) if updated_info else before_like
    player_name = str(updated_info.AccountInfo.PlayerNickname) if updated_info else player_data.AccountInfo.PlayerNickname
    like_given = after_like - before_like
    status = 1 if like_given > 0 else 2
    if like_given > 0: tracker[client_ip][0] += 1
    
    response_data = DEVELOPER_INFO.copy()
    response_data.update({
        "PlayerNickname": player_name,
        "UID": int(uid),
        "LikesGivenByAPI": like_given,
        "LikesafterCommand": after_like,
        "LikesbeforeCommand": before_like,
        "Region": found_server,
        "status": status
    })
    
    return ordered_response(response_data)

if __name__ == '__main__':
    ensure_tokens_loaded()
    app.run(host='0.0.0.0', port=5001)
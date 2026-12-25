#!/usr/bin/env python3
"""Kirim kode Python ke Blender yang sedang jalan lewat addon MCP for Blender.

    python blpy.py 'print(len(bpy.data.objects))'
    python blpy.py -f build_character.py
    python blpy.py ping
    python blpy.py scene

Addon yang terpasang ternyata BUKAN server WebSocket sungguhan: di port 9876
ada socket TCP polos yang menunggu satu objek JSON diformat sebagai
`{"type": "execute_code", "params": {"code": "..."}}` lalu membalas satu
objek JSON. Tidak ada handshake HTTP, tidak ada frame, tidak ada masking.
Riset awalnya mengira pakai websocket karena memang begitu dokumentasi
addonnya, dan yang terjadi: `websockets.connect()` menggantung sampai
timeout karena server tidak pernah membalas upgrade request.

Karena itu klien di sini mencoba handshake WebSocket dulu, dan kalau tidak
dijawab dalam `--handshake-timeout` detik, turun ke mode TCP polos. Dengan
begitu skrip yang sama masih jalan di mesin yang addonnya versi websocket.
"""

import argparse
import base64
import json
import os
import socket
import struct
import sys
import time

HOST = os.environ.get("BLENDER_MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("BLENDER_MCP_PORT", "9876"))

# 30 detik sesuai permintaan. Kode yang benar-benar panjang (bake, import
# ratusan file) memang perlu dinaikkan lewat --timeout, bukan dipaksa lewat
# batas ini.
DEFAULT_TIMEOUT = 30.0

# Lebih pendek dari timeout utama, karena ini hanya menunggu 101 Switching
# Protocols yang normalnya dijawab dalam satu round trip.
HANDSHAKE_TIMEOUT = 1.5

EXIT_OK = 0
EXIT_FAILED = 1        # Blender menjawab, tapi kodenya error
EXIT_NO_BLENDER = 2    # tidak bisa tersambung


class BlenderUnavailable(Exception):
    """Tidak ada yang mendengarkan, atau Blender menutup koneksi di tengah jalan."""


class BlenderTimeout(Exception):
    """Blender menerima perintah tapi tidak membalas dalam batas waktu."""


# ---------------------------------------------------------------------------
# Transport


def _recv_message(sock, deadline):
    """Baca sampai satu objek JSON utuh terbentuk.

    Server membalas dengan satu `sendall`, tapi boundary TCP tidak wajib sama
    dengan boundary pesan, jadi tetap diakumulasi sampai `json.loads` berhasil.
    Sengaja tidak memakai penanda "sudah selesai" lain: dokumen yang dibalik
    addon selalu satu objek JSON, dan mengandalkan itu lebih tahan terhadap
    pesan besar yang terpotong.
    """
    buffer = b""
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise BlenderTimeout()
        sock.settimeout(remaining)
        try:
            chunk = sock.recv(65536)
        except socket.timeout:
            raise BlenderTimeout() from None
        if not chunk:
            if buffer.strip():
                # Koneksi ditutup di tengah pesan. Pesan galat yang terlihat
                # separuh lebih menyesatkan daripada tidak ada sama sekali.
                raise BlenderUnavailable(
                    "Blender menutup koneksi sebelum balasan selesai terkirim"
                )
            raise BlenderUnavailable("Blender menutup koneksi tanpa membalas")
        buffer += chunk
        try:
            return json.loads(buffer.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            # Belum lengkap, atau karakter multi-byte terpotong di batas chunk.
            continue


def _call_raw(host, port, payload, deadline):
    try:
        sock = socket.create_connection((host, port), timeout=HANDSHAKE_TIMEOUT)
    except (ConnectionRefusedError, socket.timeout, OSError) as exc:
        raise BlenderUnavailable(str(exc) or type(exc).__name__) from None
    with sock:
        sock.sendall(json.dumps(payload).encode("utf-8"))
        return _recv_message(sock, deadline)


def _encode_client_frame(text):
    """Frame teks WebSocket dari klien, wajib di-mask (RFC 6455 5.3)."""
    data = text.encode("utf-8")
    header = bytearray([0x81])
    length = len(data)
    if length < 126:
        header.append(0x80 | length)
    elif length < 65536:
        header.append(0x80 | 126)
        header += struct.pack("!H", length)
    else:
        header.append(0x80 | 127)
        header += struct.pack("!Q", length)
    mask = os.urandom(4)
    header += mask
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
    return bytes(header) + masked


def _read_server_frame(sock, deadline):
    """Baca satu frame teks dari server. Hanya menangani jalur yang dipakai
    addon: frame teks utuh tanpa fragmentasi."""
    def read_exact(n):
        out = b""
        while len(out) < n:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise BlenderTimeout()
            sock.settimeout(remaining)
            try:
                part = sock.recv(n - len(out))
            except socket.timeout:
                raise BlenderTimeout() from None
            if not part:
                raise BlenderUnavailable("Blender menutup koneksi tanpa membalas")
            out += part
        return out

    first, second = read_exact(2)
    length = second & 0x7F
    if length == 126:
        length = struct.unpack("!H", read_exact(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", read_exact(8))[0]
    if second & 0x80:
        read_exact(4)  # server tidak seharusnya mem-mask, tapi jangan tersesat
    payload = read_exact(length)
    return json.loads(payload.decode("utf-8"))


def _call_websocket(host, port, payload, deadline):
    """Jalur untuk server yang benar-benar WebSocket. Mengembalikan None kalau
    server ternyata tidak menjawab upgrade, supaya pemanggil turun ke TCP."""
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    request = (
        f"GET / HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        f"Upgrade: websocket\r\n"
        f"Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n\r\n"
    )
    try:
        sock = socket.create_connection((host, port), timeout=HANDSHAKE_TIMEOUT)
    except (ConnectionRefusedError, socket.timeout, OSError) as exc:
        # Sama seperti _call_raw: tidak ada yang mendengarkan. Dilempar sebagai
        # BlenderUnavailable supaya call() langsung berhenti, bukan mencoba
        # mode polos ke port yang jelas-jelas kosong.
        raise BlenderUnavailable(str(exc) or type(exc).__name__) from None
    try:
        sock.sendall(request.encode("ascii"))
        sock.settimeout(HANDSHAKE_TIMEOUT)
        try:
            reply = sock.recv(4096)
        except socket.timeout:
            return None
        if not reply.startswith(b"HTTP/1.1 101"):
            return None
        sock.sendall(_encode_client_frame(json.dumps(payload)))
        return _read_server_frame(sock, deadline)
    finally:
        sock.close()


def call(payload, deadline, host=HOST, port=PORT):
    """Kirim satu perintah, kembalikan satu balasan (dict).

    Handshake WebSocket dibatasi percobaan pertama saja. Kalau mode polos yang
    bekerja, semua perintah berikutnya langsung ke situ.
    """
    global _transport
    if _transport != "raw":
        try:
            response = _call_websocket(host, port, payload, deadline)
            if response is not None:
                _transport = "websocket"
                return response
            _transport = "raw"
        except BlenderUnavailable:
            raise
    return _call_raw(host, port, payload, deadline)


_transport = None


# ---------------------------------------------------------------------------
# Perintah


def run_code(code, timeout, host=HOST, port=PORT):
    deadline = time.monotonic() + timeout
    return call(
        {"type": "execute_code", "params": {"code": code}},
        deadline, host, port,
    )


def ping(timeout, host=HOST, port=PORT):
    deadline = time.monotonic() + timeout
    return call({"type": "ping"}, deadline, host, port)


def addon_info(timeout, host=HOST, port=PORT):
    deadline = time.monotonic() + timeout
    return call({"type": "get_addon_info"}, deadline, host, port)


def describe_error(response):
    """Ubah balasan error addon jadi tiga baris: jenis, pesan, traceback.

    `execute_code` melempar Exception dengan isi json (exception_type, message,
    traceback). Dulu semuanya dijejalkan ke satu string, dan traceback-nya
    penuh `\\n` literal sehingga terbaca sebagai satu baris raksasa.
    """
    message = response.get("message", "")
    try:
        detail = json.loads(message)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(detail, dict) or "traceback" not in detail:
        return None
    return detail


SCENE_CODE = r"""
import bpy
scene = bpy.context.scene
objects = list(scene.objects)
print("scene   :", scene.name)
print("engine  :", scene.render.engine)
print("units   :", scene.unit_settings.system)
print("frames  :", f"{scene.frame_start}-{scene.frame_end} @ {scene.render.fps} fps")
res = scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage
print("res     :", f"{res[0]}x{res[1]} @ {res[2]}%")
print("objects :", len(objects))
by_type = {}
for obj in objects:
    by_type[obj.type] = by_type.get(obj.type, 0) + 1
if by_type:
    print("types   :", ", ".join(f"{k}={v}" for k, v in sorted(by_type.items())))
for obj in objects:
    loc = obj.location
    extra = ""
    if obj.type == 'MESH':
        extra = f"  verts={len(obj.data.vertices)} polys={len(obj.data.polygons)}"
    elif obj.type == 'ARMATURE':
        extra = f"  bones={len(obj.data.bones)}"
    print(f"  - {obj.name}  [{obj.type}]  at ({loc.x:.2f}, {loc.y:.2f}, {loc.z:.2f}){extra}")
"""


def main():
    parser = argparse.ArgumentParser(
        prog="blpy.py",
        description="Jalankan Python di Blender yang sedang jalan, lewat addon MCP for Blender.",
    )
    parser.add_argument(
        "code",
        nargs="?",
        help="kode Python yang akan dijalankan di Blender",
    )
    parser.add_argument(
        "-f", "--file",
        help="berkas .py yang akan dijalankan di Blender",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"batas tunggu balasan dalam detik (default {DEFAULT_TIMEOUT:g})",
    )
    parser.add_argument(
        "--host",
        default=HOST,
        help=f"alamat addon (default {HOST}, atau env BLENDER_MCP_HOST)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=PORT,
        help=f"port addon (default {PORT}, atau env BLENDER_MCP_PORT)",
    )
    args = parser.parse_args()

    code = args.code
    if args.file:
        if code is not None:
            parser.error("pilih salah satu: kode langsung atau -f, bukan keduanya")
        try:
            with open(args.file, "r", encoding="utf-8") as handle:
                code = handle.read()
        except OSError as exc:
            print(f"blpy: tidak bisa membaca {args.file}: {exc}", file=sys.stderr)
            return EXIT_FAILED
    if code is None:
        parser.error("butuh kode, -f berkas.py, atau salah satu dari: ping, scene")

    subcommand = code.strip() if not args.file else None
    try:
        if subcommand == "ping":
            response = ping(args.timeout, args.host, args.port)
            result = response.get("result") or {}
            if response.get("status") == "success" and result.get("pong"):
                info = addon_info(args.timeout, args.host, args.port).get("result") or {}
                version = info.get("blender_version", "?")
                addon_version = ".".join(str(p) for p in info.get("addon_version", [])) or "?"
                protocol = info.get("protocol_version", "?")
                print(f"pong dari Blender {version}")
                print(f"addon   : {info.get('name', '?')} v{addon_version}, protokol {protocol}")
                print(f"transport: {_transport}")
                return EXIT_OK
            print(f"balasan ping tidak dikenali: {response}", file=sys.stderr)
            return EXIT_FAILED

        if subcommand == "scene":
            response = run_code(SCENE_CODE, args.timeout, args.host, args.port)
        else:
            response = run_code(code, args.timeout, args.host, args.port)
    except BlenderUnavailable as exc:
        print(
            f"blpy: tidak bisa tersambung ke addon MCP di {args.host}:{args.port}\n"
            f"      {exc}\n"
            "      Blender kemungkinan tidak jalan, atau addon MCP for Blender\n"
            "      belum diaktifkan / servernya belum dinyalakan di sidebar N-panel.\n"
            f"      Cek dengan: lsof -nP -iTCP:{args.port} -sTCP:LISTEN",
            file=sys.stderr,
        )
        return EXIT_NO_BLENDER
    except BlenderTimeout:
        print(
            f"blpy: Blender tidak membalas dalam {args.timeout:g} detik.\n"
            "      Kemungkinan Blender sedang sibuk (modal operator, dialog, atau\n"
            "      render). Coba --timeout lebih besar setelah dialognya ditutup.",
            file=sys.stderr,
        )
        return EXIT_FAILED

    if response.get("status") == "success":
        # execute_code membungkus stdout ke result.result. Biarkan kosong, karena
        # banyak skrip mendesain diri untuk tidak bicara saat berhasil.
        result = response.get("result")
        if isinstance(result, dict):
            sys.stdout.write(result.get("result", ""))
        elif result:
            print(result)
        return EXIT_OK

    detail = describe_error(response)
    if detail:
        # traceback dari addon sudah berakhir dengan baris "KeyError: ...", jadi
        # menambahkannya lagi hanya bikin pesan yang sama terbaca dua kali.
        tb = detail.get("traceback", "").rstrip()
        if tb:
            print(tb, file=sys.stderr)
        else:
            print(f"{detail.get('exception_type', 'Error')}: {detail.get('message', '')}", file=sys.stderr)
    else:
        message = response.get("message", "")
        # Error dari handler selain execute_code (mis. get_addon_info) juga
        # dijejalkan sebagai JSON string, tapi tanpa traceback. Tetap tampilkan
        # isinya, jangan `str()` mentah yang terbaca seperti dictionary.
        try:
            parsed = json.loads(message)
            message = parsed.get("message", message) if isinstance(parsed, dict) else message
        except (json.JSONDecodeError, TypeError):
            pass
        print(f"blpy: Blender menolak perintah: {message}", file=sys.stderr)
    return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())

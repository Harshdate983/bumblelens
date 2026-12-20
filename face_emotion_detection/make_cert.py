"""
Create a self-signed HTTPS certificate for BumbleLens (used by `server.py --https`).

Why: browsers only allow live camera access (getUserMedia) on HTTPS or localhost.
Opening http://192.168.x.x on a phone blocks the camera, so we serve HTTPS instead.

Usage:
    python make_cert.py            # writes certs/cert.pem + certs/key.pem
    python make_cert.py --force    # regenerate

After starting `python server.py --https`, open https://<LAN-IP>:8000 on the phone and
accept the "Advanced -> Proceed" warning once (the certificate is self-signed).
"""

import argparse
import datetime as dt
import ipaddress
import os
import socket

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CERT_DIR = os.path.join(BASE_DIR, "certs")
CERT_FILE = os.path.join(CERT_DIR, "cert.pem")
KEY_FILE = os.path.join(CERT_DIR, "key.pem")
VALID_DAYS = 365


def _local_ips():
    ips = {"127.0.0.1"}
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ips.add(s.getsockname()[0])
        finally:
            s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith("0."))


def _cert_covers(cert: x509.Certificate, ips) -> bool:
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except x509.ExtensionNotFound:
        return False
    names = {str(ip) for ip in san.get_values_for_type(x509.IPAddress)}
    return all(ip in names for ip in ips)


def _cert_valid(cert_path: str) -> bool:
    try:
        with open(cert_path, "rb") as f:
            cert = x509.load_pem_x509_certificate(f.read())
        now = dt.datetime.now(dt.timezone.utc)
        return cert.not_valid_before_utc <= now < cert.not_valid_after_utc and _cert_covers(cert, _local_ips())
    except Exception:
        return False


def make_cert(force: bool = False):
    """Generate certs/cert.pem + certs/key.pem. Returns (cert_path, key_path)."""
    os.makedirs(CERT_DIR, exist_ok=True)
    if not force and os.path.isfile(CERT_FILE) and os.path.isfile(KEY_FILE) and _cert_valid(CERT_FILE):
        return CERT_FILE, KEY_FILE

    ips = _local_ips()
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "BumbleLens (local dev)"),
        x509.NameAttribute(NameOID.COMMON_NAME, "BumbleLens local server"),
    ])
    now = dt.datetime.now(dt.timezone.utc)
    san = [x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("::1"))]
    san += [x509.IPAddress(ipaddress.ip_address(ip)) for ip in ips]
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=5))
        .not_valid_after(now + dt.timedelta(days=VALID_DAYS))
        .add_extension(x509.SubjectAlternativeName(san), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )

    with open(KEY_FILE, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ))
    with open(CERT_FILE, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    os.chmod(KEY_FILE, 0o600)
    return CERT_FILE, KEY_FILE


def ensure_cert():
    """Alias used by server.py --https."""
    return make_cert(force=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate BumbleLens self-signed HTTPS certificate")
    ap.add_argument("--force", action="store_true", help="regenerate even if a valid cert exists")
    args = ap.parse_args()
    cert_file, key_file = make_cert(force=args.force)
    print(f"certificate : {cert_file}")
    print(f"private key : {key_file}")
    print("covers IPs  : " + ", ".join(_local_ips()) + ", localhost")
    print("\nStart the server with:  python server.py --https")

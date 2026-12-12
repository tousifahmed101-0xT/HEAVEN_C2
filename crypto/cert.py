"""
Certificate Generator — SSL/TLS certificate generation
"""

import os
import time
import datetime
from typing import Optional, Tuple, Dict, Any
from dataclasses import dataclass, field
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtensionOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.backends import default_backend

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))


@dataclass
class CertConfig:
    """Certificate configuration"""
    country: str = "US"
    state: str = "California"
    locality: str = "San Francisco"
    organization: str = "HAVEN C2"
    common_name: str = "haven.local"
    alt_names: list = field(default_factory=list)
    key_size: int = 2048
    validity_days: int = 365
    san_dns: list = field(default_factory=list)
    san_ip: list = field(default_factory=list)


class CertificateGenerator:
    """
    SSL/TLS certificate generator
    
    Methods:
    - Generate self-signed certificate
    - Generate certificate with SAN
    - Generate CA certificate
    - Sign certificate
    - Load certificate from file
    """
    
    def __init__(self, config: Optional[CertConfig] = None):
        self.config = config or CertConfig()
        self.backend = default_backend()
    
    def generate_self_signed(self, output_dir: str = "config/certificates") -> Tuple[str, str]:
        """
        Generate a self-signed certificate
        
        Args:
            output_dir: Output directory
            
        Returns:
            (cert_path, key_path) tuple
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate private key
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=self.config.key_size,
            backend=self.backend
        )
        
        # Build subject
        subject = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, self.config.country),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, self.config.state),
            x509.NameAttribute(NameOID.LOCALITY_NAME, self.config.locality),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, self.config.organization),
            x509.NameAttribute(NameOID.COMMON_NAME, self.config.common_name),
        ])
        
        # Build certificate
        cert = x509.CertificateBuilder() \
            .subject_name(subject) \
            .issuer_name(subject) \
            .public_key(private_key.public_key()) \
            .serial_number(x509.random_serial_number()) \
            .not_valid_before(datetime.datetime.now()) \
            .not_valid_after(datetime.datetime.now() + datetime.timedelta(days=self.config.validity_days)) \
            .add_extension(
                x509.SubjectAlternativeName([
                    x509.DNSName(self.config.common_name),
                    *[x509.DNSName(name) for name in self.config.alt_names],
                ]),
                critical=False,
            ) \
            .sign(private_key, hashes.SHA256(), self.backend)
        
        # Save certificate
        cert_path = os.path.join(output_dir, "server.crt")
        with open(cert_path, 'wb') as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))
        
        # Save private key
        key_path = os.path.join(output_dir, "server.key")
        with open(key_path, 'wb') as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))
        
        return cert_path, key_path
    
    def generate_ca(self, output_dir: str = "config/certificates") -> Tuple[str, str]:
        """
        Generate a CA certificate
        
        Args:
            output_dir: Output directory
            
        Returns:
            (cert_path, key_path) tuple
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate private key
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=4096,
            backend=self.backend
        )
        
        # Build CA certificate
        subject = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, self.config.country),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, self.config.state),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, f"{self.config.organization} CA"),
            x509.NameAttribute(NameOID.COMMON_NAME, f"{self.config.common_name} CA"),
        ])
        
        cert = x509.CertificateBuilder() \
            .subject_name(subject) \
            .issuer_name(subject) \
            .public_key(private_key.public_key()) \
            .serial_number(x509.random_serial_number()) \
            .not_valid_before(datetime.datetime.now()) \
            .not_valid_after(datetime.datetime.now() + datetime.timedelta(days=3650)) \
            .add_extension(
                x509.BasicConstraints(ca=True, path_length=None),
                critical=True,
            ) \
            .add_extension(
                x509.KeyUsage(
                    digital_signature=False,
                    content_commitment=False,
                    key_encipherment=False,
                    data_encipherment=False,
                    key_agreement=False,
                    key_cert_sign=True,
                    crl_sign=True,
                    encipher_only=False,
                    decipher_only=False,
                ),
                critical=True,
            ) \
            .sign(private_key, hashes.SHA256(), self.backend)
        
        # Save CA certificate
        cert_path = os.path.join(output_dir, "ca.crt")
        with open(cert_path, 'wb') as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))
        
        # Save private key
        key_path = os.path.join(output_dir, "ca.key")
        with open(key_path, 'wb') as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))
        
        return cert_path, key_path
    
    def sign_certificate(self, csr_path: str, ca_cert_path: str, ca_key_path: str,
                         output_dir: str = "config/certificates") -> str:
        """
        Sign a certificate signing request
        
        Args:
            csr_path: CSR file path
            ca_cert_path: CA certificate path
            ca_key_path: CA private key path
            output_dir: Output directory
            
        Returns:
            Signed certificate path
        """
        # Load CSR
        with open(csr_path, 'rb') as f:
            csr = x509.load_pem_x509_csr(f.read(), self.backend)
        
        # Load CA cert
        with open(ca_cert_path, 'rb') as f:
            ca_cert = x509.load_pem_x509_certificate(f.read(), self.backend)
        
        # Load CA key
        with open(ca_key_path, 'rb') as f:
            ca_key = serialization.load_pem_private_key(f.read(), None, self.backend)
        
        # Build certificate
        cert = x509.CertificateBuilder() \
            .subject_name(csr.subject) \
            .issuer_name(ca_cert.subject) \
            .public_key(csr.public_key()) \
            .serial_number(x509.random_serial_number()) \
            .not_valid_before(datetime.datetime.now()) \
            .not_valid_after(datetime.datetime.now() + datetime.timedelta(days=self.config.validity_days)) \
            .sign(ca_key, hashes.SHA256(), self.backend)
        
        # Save certificate
        cert_path = os.path.join(output_dir, "signed.crt")
        with open(cert_path, 'wb') as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))
        
        return cert_path
    
    @staticmethod
    def load_certificate(cert_path: str):
        """Load certificate from file"""
        with open(cert_path, 'rb') as f:
            return x509.load_pem_x509_certificate(f.read(), default_backend())
    
    @staticmethod
    def load_private_key(key_path: str):
        """Load private key from file"""
        with open(key_path, 'rb') as f:
            return serialization.load_pem_private_key(f.read(), None, default_backend())
    
    @staticmethod
    def get_cert_info(cert_path: str) -> Dict[str, Any]:
        """
        Get certificate information
        
        Args:
            cert_path: Certificate file path
            
        Returns:
            Certificate information dictionary
        """
        cert = CertificateGenerator.load_certificate(cert_path)
        
        return {
            "subject": str(cert.subject),
            "issuer": str(cert.issuer),
            "serial": str(cert.serial_number),
            "valid_from": cert.not_valid_before.isoformat(),
            "valid_to": cert.not_valid_after.isoformat(),
            "fingerprint": cert.fingerprint(hashes.SHA256()).hex(),
            "has_san": cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME) is not None
        }
    
    @staticmethod
    def check_expiry(cert_path: str, days_threshold: int = 30) -> bool:
        """
        Check if certificate is expiring soon
        
        Args:
            cert_path: Certificate file path
            days_threshold: Days threshold for warning
            
        Returns:
            True if expiring soon
        """
        cert = CertificateGenerator.load_certificate(cert_path)
        remaining = (cert.not_valid_after - datetime.datetime.now()).days
        return remaining < days_threshold
    
    def generate_leaf(self, output_dir: str = "config/certificates") -> Tuple[str, str]:
        """
        Generate a leaf certificate (for HTTPS listeners)
        
        Args:
            output_dir: Output directory
            
        Returns:
            (cert_path, key_path) tuple
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate private key
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=self.backend
        )
        
        # Build subject
        subject = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, self.config.country),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, self.config.organization),
            x509.NameAttribute(NameOID.COMMON_NAME, self.config.common_name),
        ])
        
        # SAN list
        san_list = [x509.DNSName(self.config.common_name)]
        for name in self.config.alt_names:
            san_list.append(x509.DNSName(name))
        for ip in self.config.san_ip:
            san_list.append(x509.IPAddress(ip))
        
        # Build certificate
        cert = x509.CertificateBuilder() \
            .subject_name(subject) \
            .issuer_name(subject) \
            .public_key(private_key.public_key()) \
            .serial_number(x509.random_serial_number()) \
            .not_valid_before(datetime.datetime.now()) \
            .not_valid_after(datetime.datetime.now() + datetime.timedelta(days=self.config.validity_days)) \
            .add_extension(
                x509.SubjectAlternativeName(san_list),
                critical=False,
            ) \
            .add_extension(
                x509.BasicConstraints(ca=False, path_length=None),
                critical=True,
            ) \
            .add_extension(
                x509.KeyUsage(
                    digital_signature=True,
                    content_commitment=False,
                    key_encipherment=True,
                    data_encipherment=False,
                    key_agreement=False,
                    key_cert_sign=False,
                    crl_sign=False,
                    encipher_only=False,
                    decipher_only=False,
                ),
                critical=True,
            ) \
            .add_extension(
                x509.ExtendedKeyUsage([
                    x509.ExtendedKeyUsageOID.SERVER_AUTH,
                    x509.ExtendedKeyUsageOID.CLIENT_AUTH,
                ]),
                critical=False,
            ) \
            .sign(private_key, hashes.SHA256(), self.backend)
        
        # Save certificate
        cert_path = os.path.join(output_dir, "server.crt")
        with open(cert_path, 'wb') as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))
        
        # Save private key
        key_path = os.path.join(output_dir, "server.key")
        with open(key_path, 'wb') as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))
        
        return cert_path, key_path

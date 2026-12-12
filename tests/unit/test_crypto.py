#!/usr/bin/env python3
"""
Unit Tests — Crypto Engine
Tests for AES, XOR, RC4, ChaCha20, and Polymorphic encryption
"""

import unittest
import os
import sys
import tempfile
import time

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from crypto.aes import AESEngine
from crypto.xor import XOREngine
from crypto.rc4 import RC4Engine
from crypto.chacha import ChaCha20Engine
from crypto.poly import PolymorphicEngine, PolyConfig
from crypto.key import KeyDerivation


class TestCrypto(unittest.TestCase):
    """Test all crypto engines"""
    
    def setUp(self):
        """Set up test data"""
        self.test_data = b"Hello, HAVEN C2 Framework! This is a test message."
        self.test_string = "Hello, HAVEN C2 Framework!"
        self.test_file_content = b"Test file content for encryption"
    
    # ─── AES Tests ──────────────────────────────────────────────
    
    def test_aes_encrypt_decrypt(self):
        """Test AES encryption and decryption"""
        engine = AESEngine()
        
        encrypted = engine.encrypt(self.test_data)
        decrypted = engine.decrypt(encrypted)
        
        self.assertNotEqual(encrypted, self.test_data)
        self.assertEqual(decrypted, self.test_data)
    
    def test_aes_from_password(self):
        """Test AES from password"""
        password = "test_password_123"
        engine = AESEngine.from_password(password)
        
        encrypted = engine.encrypt(self.test_data)
        decrypted = engine.decrypt(encrypted)
        
        self.assertEqual(decrypted, self.test_data)
    
    def test_aes_file_encryption(self):
        """Test AES file encryption"""
        engine = AESEngine()
        
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(self.test_file_content)
            temp_path = f.name
        
        try:
            encrypted_path = engine.encrypt_file(temp_path)
            self.assertTrue(os.path.exists(encrypted_path))
            
            decrypted_path = engine.decrypt_file(encrypted_path)
            self.assertTrue(os.path.exists(decrypted_path))
            
            with open(decrypted_path, 'rb') as f:
                content = f.read()
            self.assertEqual(content, self.test_file_content)
            
            os.unlink(encrypted_path)
            os.unlink(decrypted_path)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_aes_base64(self):
        """Test AES base64 encoding/decoding"""
        engine = AESEngine()
        
        encrypted = engine.encrypt(self.test_data)
        b64 = engine.to_base64(encrypted)
        decrypted_b64 = engine.from_base64(b64)
        
        self.assertEqual(decrypted_b64, encrypted)
    
    # ─── XOR Tests ──────────────────────────────────────────────
    
    def test_xor_single_byte(self):
        """Test XOR single-byte encryption"""
        key = 0xAA
        engine = XOREngine(key)
        
        encrypted = engine.encrypt(self.test_data)
        decrypted = engine.decrypt(encrypted)
        
        self.assertNotEqual(encrypted, self.test_data)
        self.assertEqual(decrypted, self.test_data)
    
    def test_xor_multi_byte(self):
        """Test XOR multi-byte encryption"""
        key = b"\xAA\xBB\xCC\xDD"
        engine = XOREngine(key)
        
        encrypted = engine.encrypt(self.test_data)
        decrypted = engine.decrypt(encrypted)
        
        self.assertEqual(decrypted, self.test_data)
    
    def test_xor_generate_key(self):
        """Test XOR key generation"""
        key1 = XOREngine.generate_key(1)
        key2 = XOREngine.generate_key(16)
        
        self.assertEqual(len(key1), 1)
        self.assertEqual(len(key2), 16)
        self.assertNotEqual(key1, key2)
    
    def test_xor_file_encryption(self):
        """Test XOR file encryption"""
        key = 0xAA
        engine = XOREngine(key)
        
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(self.test_file_content)
            temp_path = f.name
        
        try:
            encrypted_path = engine.encrypt_file(temp_path)
            self.assertTrue(os.path.exists(encrypted_path))
            
            decrypted_path = engine.decrypt_file(encrypted_path)
            self.assertTrue(os.path.exists(decrypted_path))
            
            with open(decrypted_path, 'rb') as f:
                content = f.read()
            self.assertEqual(content, self.test_file_content)
            
            os.unlink(encrypted_path)
            os.unlink(decrypted_path)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_xor_bruteforce(self):
        """Test XOR brute-force"""
        key = 0x42
        engine = XOREngine(key)
        encrypted = engine.encrypt(b"Test")
        
        possible_keys = XOREngine.brute_force_single(encrypted, b"Tes")
        self.assertIn(key, possible_keys)
    
    # ─── RC4 Tests ──────────────────────────────────────────────
    
    def test_rc4_encrypt_decrypt(self):
        """Test RC4 encryption and decryption"""
        key = b"test_key_12345678"
        engine = RC4Engine(key)
        
        encrypted = engine.encrypt(self.test_data)
        decrypted = engine.decrypt(encrypted)
        
        self.assertNotEqual(encrypted, self.test_data)
        self.assertEqual(decrypted, self.test_data)
    
    def test_rc4_string_key(self):
        """Test RC4 with string key"""
        key = "test_key"
        engine = RC4Engine(key)
        
        encrypted = engine.encrypt(self.test_data)
        decrypted = engine.decrypt(encrypted)
        
        self.assertEqual(decrypted, self.test_data)
    
    def test_rc4_file_encryption(self):
        """Test RC4 file encryption"""
        key = b"test_key_12345678"
        engine = RC4Engine(key)
        
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(self.test_file_content)
            temp_path = f.name
        
        try:
            encrypted_path = engine.encrypt_file(temp_path)
            self.assertTrue(os.path.exists(encrypted_path))
            
            decrypted_path = engine.decrypt_file(encrypted_path)
            self.assertTrue(os.path.exists(decrypted_path))
            
            with open(decrypted_path, 'rb') as f:
                content = f.read()
            self.assertEqual(content, self.test_file_content)
            
            os.unlink(encrypted_path)
            os.unlink(decrypted_path)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_rc4_derive_key(self):
        """Test RC4 key derivation"""
        password = "test_password"
        key = RC4Engine.derive_key(password)
        
        self.assertEqual(len(key), 16)
        
        # Same password should produce different keys with different salts
        key2 = RC4Engine.derive_key(password)
        self.assertNotEqual(key, key2)
    
    # ─── ChaCha20 Tests ──────────────────────────────────────────
    
    def test_chacha_encrypt_decrypt(self):
        """Test ChaCha20 encryption and decryption"""
        engine = ChaCha20Engine()
        
        encrypted = engine.encrypt(self.test_data)
        decrypted = engine.decrypt(encrypted)
        
        self.assertNotEqual(encrypted, self.test_data)
        self.assertEqual(decrypted, self.test_data)
    
    def test_chacha_from_password(self):
        """Test ChaCha20 from password"""
        password = "test_password_123"
        engine = ChaCha20Engine.from_password(password)
        
        encrypted = engine.encrypt(self.test_data)
        decrypted = engine.decrypt(encrypted)
        
        self.assertEqual(decrypted, self.test_data)
    
    def test_chacha_with_associated_data(self):
        """Test ChaCha20 with associated data"""
        engine = ChaCha20Engine()
        associated = b"additional_data"
        
        encrypted = engine.encrypt(self.test_data, associated)
        decrypted = engine.decrypt(encrypted, associated)
        
        self.assertEqual(decrypted, self.test_data)
        
        # Wrong associated data should fail
        with self.assertRaises(Exception):
            engine.decrypt(encrypted, b"wrong_data")
    
    def test_chacha_file_encryption(self):
        """Test ChaCha20 file encryption"""
        engine = ChaCha20Engine()
        
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(self.test_file_content)
            temp_path = f.name
        
        try:
            encrypted_path = engine.encrypt_file(temp_path)
            self.assertTrue(os.path.exists(encrypted_path))
            
            decrypted_path = engine.decrypt_file(encrypted_path)
            self.assertTrue(os.path.exists(decrypted_path))
            
            with open(decrypted_path, 'rb') as f:
                content = f.read()
            self.assertEqual(content, self.test_file_content)
            
            os.unlink(encrypted_path)
            os.unlink(decrypted_path)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    # ─── Polymorphic Tests ──────────────────────────────────────
    
    def test_polymorphic_encrypt_decrypt(self):
        """Test polymorphic encryption and decryption"""
        config = PolyConfig(algorithm="random", iterations=3)
        engine = PolymorphicEngine(config)
        
        encrypted, metadata = engine.encrypt(self.test_data)
        decrypted = engine.decrypt(encrypted)
        
        self.assertEqual(decrypted, self.test_data)
        self.assertIn("algorithm", metadata)
        self.assertIn("iterations", metadata)
    
    def test_polymorphic_file_encryption(self):
        """Test polymorphic file encryption"""
        engine = PolymorphicEngine()
        
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(self.test_file_content)
            temp_path = f.name
        
        try:
            encrypted, _ = engine.encrypt(self.test_file_content)
            encrypted_path = temp_path + ".enc"
            with open(encrypted_path, 'wb') as f:
                f.write(encrypted)
            
            self.assertTrue(os.path.exists(encrypted_path))
            
            decrypted = engine.decrypt(encrypted)
            self.assertEqual(decrypted, self.test_file_content)
            
            os.unlink(encrypted_path)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_polymorphic_obfuscation(self):
        """Test polymorphic obfuscation"""
        data = b"test_data_123"
        obfuscated = PolymorphicEngine.obfuscate_data(data)
        deobfuscated = PolymorphicEngine.deobfuscate_data(obfuscated)
        
        self.assertEqual(deobfuscated, data)
        self.assertNotEqual(obfuscated, data)
    
    def test_polymorphic_random_config(self):
        """Test random config generation"""
        config = PolymorphicEngine.generate_random_config()
        
        self.assertIn(config.algorithm, ['aes', 'xor', 'rc4', 'chacha', 'random'])
        self.assertIn(config.key_length, [16, 24, 32])
        self.assertTrue(1 <= config.iterations <= 5)
    
    # ─── Key Derivation Tests ──────────────────────────────────
    
    def test_pbkdf2(self):
        """Test PBKDF2 key derivation"""
        password = "test_password"
        key, salt = KeyDerivation.pbkdf2(password)
        
        self.assertEqual(len(key), 32)
        self.assertEqual(len(salt), 16)
        
        # Same password should produce same key with same salt
        key2, _ = KeyDerivation.pbkdf2(password, salt)
        self.assertEqual(key, key2)
    
    def test_hkdf(self):
        """Test HKDF key derivation"""
        ikm = b"input_key_material"
        key = KeyDerivation.hkdf(ikm, length=32)
        
        self.assertEqual(len(key), 32)
        
        # Different info should produce different keys
        key2 = KeyDerivation.hkdf(ikm, info=b"context1", length=32)
        self.assertNotEqual(key, key2)
    
    def test_derive_aes_key(self):
        """Test AES key derivation"""
        password = "test_password"
        key, salt = KeyDerivation.derive_aes_key(password)
        
        self.assertEqual(len(key), 32)
        self.assertEqual(len(salt), 16)
    
    def test_generate_symmetric_key(self):
        """Test symmetric key generation"""
        aes_key = KeyDerivation.generate_symmetric_key("aes")
        rc4_key = KeyDerivation.generate_symmetric_key("rc4")
        
        self.assertEqual(len(aes_key), 32)
        self.assertEqual(len(rc4_key), 16)
        self.assertNotEqual(aes_key, rc4_key)
    
    def test_key_strength(self):
        """Test key strength checking"""
        weak_key = b"\x00" * 8
        strong_key = os.urandom(32)
        
        weak_strength = KeyDerivation.check_strength(weak_key)
        strong_strength = KeyDerivation.check_strength(strong_key)
        
        self.assertEqual(weak_strength["strength"], "weak")
        self.assertEqual(strong_strength["strength"], "strong")
    
    # ─── RSA Tests ──────────────────────────────────────────────
    
    def test_rsa_keypair(self):
        """Test RSA keypair generation"""
        private, public = KeyDerivation.generate_rsa_keypair(2048)
        
        self.assertIsNotNone(private)
        self.assertIsNotNone(public)
        self.assertTrue(b"BEGIN PRIVATE KEY" in private)
        self.assertTrue(b"BEGIN PUBLIC KEY" in public)


if __name__ == "__main__":
    unittest.main()

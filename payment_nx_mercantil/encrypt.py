import hashlib
import base64
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

# --- Helper function to derive the key, avoiding code repetition ---
def _derive_key(key: str) -> bytes:
    """
    Derives the encryption key from a secret string, matching the JavaScript logic.
    1. Hashes the key with SHA256.
    2. Takes the first half of the hex digest (32 chars = 16 bytes = 128 bits).
    3. Returns it as bytes.
    """
    # 1. Convertir la llave secreta en un hash SHA256
    cipher_key_hash = hashlib.sha256(key.encode('utf-8')).hexdigest()
    
    # 2. OBTENER LOS PRIMEROS 16 BYTES (32 caracteres hexadecimales) DEL HASH
    # Nota: Esto crea una clave de 128 bits (AES-128), no 256.
    first_half = cipher_key_hash[:32]
    
    # 3. Convertir la cadena hexadecimal a bytes para usarla como clave
    return bytes.fromhex(first_half)

# --- ENCRYPTION FUNCTION ---
def encrypt_aes(message: str, key: str) -> str:
    """
    Encrypts a message using AES-128/ECB, returning a Base64 encoded string.
    """
    # Derivar la clave de encriptación
    key_bytes = _derive_key(key)
    
    # Crear el objeto de cifrado AES en modo ECB
    cipher = AES.new(key_bytes, AES.MODE_ECB)
    
    # Convertir el mensaje a bytes, aplicar padding y encriptar
    message_bytes = message.encode('utf-8')
    padded_message = pad(message_bytes, AES.block_size)
    encrypted_bytes = cipher.encrypt(padded_message)
    
    # Codificar el resultado en Base64 y devolverlo como string
    return base64.b64encode(encrypted_bytes).decode('utf-8')

# --- DECRYPTION FUNCTION ---
def decrypt_aes(encrypted_message_b64: str, key: str) -> str:
    """
    Decrypts a Base64 encoded message using AES-128/ECB.
    """
    # Derivar la clave de encriptación
    key_bytes = _derive_key(key)
    
    # Decodificar el mensaje de Base64 a bytes
    encrypted_bytes = base64.b64decode(encrypted_message_b64)

    # Crear el objeto de cifrado AES en modo ECB
    cipher = AES.new(key_bytes, AES.MODE_ECB)
    
    # Desencriptar los bytes y remover el padding
    decrypted_padded_bytes = cipher.decrypt(encrypted_bytes)
    decrypted_bytes = unpad(decrypted_padded_bytes, AES.block_size)
    
    # Convertir el resultado de vuelta a un string UTF-8
    return decrypted_bytes.decode('utf-8')
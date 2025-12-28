import 'dart:convert';
import 'dart:typed_data'; // <--- Added this import
import 'package:crypto/crypto.dart';
import 'package:encrypt/encrypt.dart';

class MessageEncryption {
  late Encrypter _encrypter;

  MessageEncryption({String? password}) {
    // Default password to match your server's default
    final pass = password ?? "network_chat_2024";
    
    // 1. Hash the password with SHA256
    final bytes = utf8.encode(pass);
    final digest = sha256.convert(bytes);

    // FIXED: Pass raw bytes directly to Key.
    // (Old code crashed because Key.fromBase64 didn't like base64Url characters)
    final key = Key(Uint8List.fromList(digest.bytes));
    
    // 2. Initialize Fernet
    final fernet = Fernet(key);
    _encrypter = Encrypter(fernet);
  }

  String encrypt(String message) {
    try {
      final encrypted = _encrypter.encrypt(message);
      return encrypted.base64;
    } catch (e) {
      print("Encryption Error: $e");
      return "";
    }
  }

  String? decrypt(String encryptedMessage) {
    try {
      final cleanMsg = encryptedMessage.trim();
      if (cleanMsg.isEmpty) return null;

      final decrypted = _encrypter.decrypt64(cleanMsg);
      return decrypted;
    } catch (e) {
      return null;
    }
  }
}

import 'package:flutter/material.dart';
import 'encryption.dart';
import 'socket_service.dart';

class AppState extends ChangeNotifier {
  final SocketService _socket = SocketService();
  final MessageEncryption _encryption = MessageEncryption();
  
  bool isConnected = false;
  String? username;
  String currentChatReceiver = "ALL"; // Default to Public Chat
  
  List<String> users = [];
  Map<String, List<Map<String, String>>> messages = {"ALL": []};
  
  String statusMessage = "";
  Color statusColor = Colors.grey;

  void connect(String ip, String user, String pass, String action) async {
    setStatus("Connecting...", Colors.amber);
    
    try {
      if (!isConnected) {
        await _socket.connect(ip, 5555);
        _socket.onMessage = _handleIncomingMessage;
        _socket.onDisconnect = () {
          isConnected = false;
          setStatus("Disconnected", Colors.red);
          notifyListeners();
        };
      }

      // Send Auth Request
      final authPayload = "AUTH|$action|$user|$pass";
      final encrypted = _encryption.encrypt(authPayload);
      _socket.sendRaw(encrypted);
      
      // Store temp username
      username = user;

    } catch (e) {
      setStatus("Error: $e", Colors.red);
      isConnected = false;
    }
  }

  void sendMessage(String text) {
    if (text.isEmpty) return;
    
    // Protocol: MSG|TIME|SENDER|RECEIVER|CONTENT
    // Note: Time is dummy, server timestamps it.
    final msg = "MSG|00:00|$username|$currentChatReceiver|$text";
    final encrypted = _encryption.encrypt(msg);
    _socket.sendRaw(encrypted);
  }

  void switchChat(String receiver) {
    currentChatReceiver = receiver;
    notifyListeners();
  }

  void _handleIncomingMessage(String rawEncrypted) {
    final decrypted = _encryption.decrypt(rawEncrypted);
    if (decrypted == null) return;

    final parts = decrypted.split('|');
    if (parts.isEmpty) return; // Safety check
    
    final type = parts[0];

    if (type == "AUTH_RESPONSE") {
      final success = parts[1] == "SUCCESS";
      // Join remaining parts in case the error message contained a pipe
      final msg = parts.length > 2 ? parts.sublist(2).join('|') : "";
      
      if (success) {
        isConnected = true;
        setStatus("Connected!", Colors.green);
      } else {
        isConnected = false;
        setStatus("Auth Failed: $msg", Colors.red);
        _socket.disconnect();
      }
    } 
    else if (type == "USER_LIST") {
      if (parts.length > 1) {
        users = parts[1].split(',').where((u) => u.isNotEmpty).toList();
        notifyListeners();
      }
    }
    else if (type == "MSG") {
      // MSG|TIME|SENDER|RECEIVER|CONTENT
      if (parts.length < 5) return; // Malformed message check

      final sender = parts[2];
      final receiver = parts[3];
      
      // CRITICAL FIX: Rejoin content if it contained pipes
      final content = parts.sublist(4).join('|');
      
      String chatId = "ALL";
      if (receiver == "ALL") {
        chatId = "ALL";
      } else if (sender == username) {
        chatId = receiver; // Message I sent
      } else {
        chatId = sender;   // Message I received
      }

      if (!messages.containsKey(chatId)) messages[chatId] = [];
      messages[chatId]!.add({
        "sender": sender,
        "content": content,
        "isMe": (sender == username).toString()
      });
      notifyListeners();
    }
    else if (type == "SYSTEM") {
      // SYSTEM|TIME|SERVER|ALL|CONTENT
      if (parts.length < 5) return;
      
      final content = parts.sublist(4).join('|'); // Fix for system messages too
      
      messages["ALL"]!.add({
        "sender": "SYSTEM",
        "content": content,
        "isMe": "false"
      });
      notifyListeners();
    }
  }

  void setStatus(String msg, Color color) {
    statusMessage = msg;
    statusColor = color;
    notifyListeners();
  }
}
import 'dart:io';
import 'dart:async';
import 'dart:typed_data';

class SocketService {
  Socket? _socket;
  Function(String)? onMessage;
  Function()? onDisconnect;

  Future<void> connect(String ip, int port) async {
    try {
      // Connect with a 5-second timeout
      _socket = await Socket.connect(ip, port, timeout: const Duration(seconds: 5));
      
      // Handle incoming data
      _socket!.listen(
        _onData,
        onError: (e) {
          print("Socket Error: $e");
          disconnect();
        },
        onDone: () {
          print("Server disconnected");
          disconnect();
        },
      );
    } catch (e) {
      throw Exception("Connection failed: $e");
    }
  }

  void disconnect() {
    _socket?.destroy();
    _socket = null;
    if (onDisconnect != null) onDisconnect!();
  }

  void sendRaw(String data) {
    if (_socket != null) {
      _socket!.write('$data\n'); // Append newline for server
    }
  }

  // Buffer to handle split packets (TCP fragmentation)
  List<int> _buffer = [];

  void _onData(Uint8List data) {
    _buffer.addAll(data);
    
    // Check for newlines (byte 10)
    while (_buffer.contains(10)) {
      final index = _buffer.indexOf(10);
      final chunk = _buffer.sublist(0, index);
      
      // Remove processed chunk + newline from buffer
      _buffer = _buffer.sublist(index + 1);
      
      final message = String.fromCharCodes(chunk).trim();
      if (message.isNotEmpty && onMessage != null) {
        onMessage!(message);
      }
    }
  }
}
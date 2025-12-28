import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'app_state.dart';
import 'login_screen.dart';
import 'chat_screen.dart';

void main() {
  runApp(
    ChangeNotifierProvider(
      create: (context) => AppState(),
      child: const ChatApp(),
    ),
  );
}

class ChatApp extends StatelessWidget {
  const ChatApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'ChatX Flutter',
      theme: ThemeData.dark().copyWith(
        scaffoldBackgroundColor: const Color(0xFF313338), // Discord Dark
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF5865F2), // Discord Blurple
          surface: Color(0xFF2B2D31),
        ),
      ),
      home: Consumer<AppState>(
        builder: (context, state, child) {
          return state.isConnected ? const ChatScreen() : const LoginScreen();
        },
      ),
    );
  }
}
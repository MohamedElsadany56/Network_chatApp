import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'app_state.dart';

class ChatScreen extends StatefulWidget {
  const ChatScreen({super.key});

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final _msgCtrl = TextEditingController();

  @override
  Widget build(BuildContext context) {
    final state = Provider.of<AppState>(context);
    final messages = state.messages[state.currentChatReceiver] ?? [];

    return Scaffold(
      appBar: AppBar(
        title: Text(state.currentChatReceiver == "ALL" ? "Public Chat" : "Chat with ${state.currentChatReceiver}"),
        backgroundColor: const Color(0xFF2B2D31),
      ),
      drawer: Drawer(
        backgroundColor: const Color(0xFF2B2D31),
        child: ListView(
          children: [
             const DrawerHeader(child: Center(child: Text("Users Online", style: TextStyle(fontSize: 20)))),
             ListTile(
               title: const Text("Public Chat"),
               leading: const Icon(Icons.public),
               selected: state.currentChatReceiver == "ALL",
               onTap: () {
                 state.switchChat("ALL");
                 Navigator.pop(context);
               },
             ),
             ...state.users.map((user) {
               if (user == state.username) return const SizedBox.shrink();
               return ListTile(
                 title: Text(user),
                 leading: const Icon(Icons.person),
                 selected: state.currentChatReceiver == user,
                 onTap: () {
                   state.switchChat(user);
                   Navigator.pop(context);
                 },
               );
             }).toList()
          ],
        ),
      ),
      body: Column(
        children: [
          Expanded(
            child: ListView.builder(
              padding: const EdgeInsets.all(10),
              itemCount: messages.length,
              itemBuilder: (ctx, i) {
                final msg = messages[i];
                final isMe = msg['isMe'] == 'true';
                final isSystem = msg['sender'] == 'SYSTEM';

                if (isSystem) {
                  return Center(
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 5),
                      child: Text(msg['content']!, style: const TextStyle(color: Colors.grey, fontStyle: FontStyle.italic)),
                    ),
                  );
                }

                return Align(
                  alignment: isMe ? Alignment.centerRight : Alignment.centerLeft,
                  child: Container(
                    margin: const EdgeInsets.symmetric(vertical: 4),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: isMe ? const Color(0xFF5865F2) : const Color(0xFF4E5058),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        if (!isMe) Text(msg['sender']!, style: const TextStyle(fontSize: 10, color: Colors.white70)),
                        Text(msg['content']!, style: const TextStyle(color: Colors.white)),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(8.0),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _msgCtrl,
                    decoration: const InputDecoration(
                      hintText: "Type a message...",
                      border: OutlineInputBorder(),
                      filled: true,
                      fillColor: Color(0xFF383A40),
                    ),
                    onSubmitted: (_) => _send(state),
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.send, color: Color(0xFF5865F2)),
                  onPressed: () => _send(state),
                )
              ],
            ),
          )
        ],
      ),
    );
  }

  void _send(AppState state) {
    if (_msgCtrl.text.isNotEmpty) {
      state.sendMessage(_msgCtrl.text);
      _msgCtrl.clear();
    }
  }
}
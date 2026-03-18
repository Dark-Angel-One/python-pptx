import 'package:flutter/material.dart';
import 'chat_screen.dart';

class ContactsScreen extends StatelessWidget {
  final List<String> contacts = ['Alice', 'Bob', 'Charlie'];

  ContactsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Contacts'),
      ),
      body: ListView.builder(
        itemCount: contacts.length,
        itemBuilder: (context, index) {
          final contact = contacts[index];
          return ListTile(
            leading: CircleAvatar(child: Text(contact[0])),
            title: Text(contact),
            onTap: () {
              Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (context) => ChatScreen(contactName: contact),
                ),
              );
            },
          );
        },
      ),
    );
  }
}

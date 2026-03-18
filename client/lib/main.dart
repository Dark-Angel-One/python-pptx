import 'package:flutter/material.dart';
import 'contacts_screen.dart';
import 'network_service.dart';
import 'bypass_service.dart';
import 'bluetooth_mesh_service.dart';

void main() {
  // Initialize service singletons/locators here in a real app
  final networkService = WebSocketNetworkService();
  final bypassService = DummyBypassService();
  final bluetoothService = DummyBluetoothMeshService();

  runApp(MyApp(
    networkService: networkService,
    bypassService: bypassService,
    bluetoothService: bluetoothService,
  ));
}

class MyApp extends StatelessWidget {
  final NetworkService networkService;
  final BypassService bypassService;
  final BluetoothMeshService bluetoothService;

  const MyApp({
    super.key,
    required this.networkService,
    required this.bypassService,
    required this.bluetoothService,
  });

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Resilient Messenger',
      theme: ThemeData(
        primarySwatch: Colors.blue,
      ),
      home: ContactsScreen(),
    );
  }
}

abstract class BluetoothMeshService {
  Future<void> startDiscovery();
  Future<void> stopDiscovery();
  Future<void> connectToPeer(String peerId);
  void broadcastMessage(String receiverId, String content);
  Stream<String> get meshMessages;
}

class DummyBluetoothMeshService implements BluetoothMeshService {
  @override
  Future<void> startDiscovery() async {
    // TODO: Implement BLE scanning/Nearby Connections
    print("Starting BLE discovery...");
  }

  @override
  Future<void> stopDiscovery() async {
    // TODO: Stop scanning
    print("Stopped BLE discovery.");
  }

  @override
  Future<void> connectToPeer(String peerId) async {
    // TODO: Connect to specific peer in range
    print("Connected to peer: \$peerId");
  }

  @override
  void broadcastMessage(String receiverId, String content) {
    // TODO: Route message through local mesh
    print("Broadcasting to mesh for \$receiverId: \$content");
  }

  @override
  Stream<String> get meshMessages => const Stream.empty();
}

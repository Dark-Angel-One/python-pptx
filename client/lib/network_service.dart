abstract class NetworkService {
  Future<void> connect(String url);
  Future<void> disconnect();
  void sendMessage(String receiverId, String content);
  Stream<String> get incomingMessages;
}

class WebSocketNetworkService implements NetworkService {
  @override
  Future<void> connect(String url) async {
    // TODO: Implement actual WebSocket connection
    print("WebSocket connecting to \$url");
  }

  @override
  Future<void> disconnect() async {
    // TODO: Implement disconnect
    print("WebSocket disconnected");
  }

  @override
  void sendMessage(String receiverId, String content) {
    // TODO: Implement message sending
    print("Sending message to \$receiverId: \$content");
  }

  @override
  Stream<String> get incomingMessages => const Stream.empty();
}

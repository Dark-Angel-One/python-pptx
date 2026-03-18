abstract class BypassService {
  Future<void> initializeXray();
  Future<void> startProxy(String configPath);
  Future<void> stopProxy();
  bool get isProxyActive;
}

class DummyBypassService implements BypassService {
  bool _active = false;

  @override
  Future<void> initializeXray() async {
    // TODO: Implement Xray/sing-box initialization
    print("Xray initialized");
  }

  @override
  Future<void> startProxy(String configPath) async {
    // TODO: Start local VPN or proxy
    _active = true;
    print("Proxy started with config: \$configPath");
  }

  @override
  Future<void> stopProxy() async {
    _active = false;
    print("Proxy stopped");
  }

  @override
  bool get isProxyActive => _active;
}

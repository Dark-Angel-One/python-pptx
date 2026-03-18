# Resilient P2P Messenger

A highly resilient messenger designed for closed groups (e.g., a school class), capable of operating under strict network censorship or without internet access entirely.

## Key Features

1. **Standard Network Routing**: Centralized fallback using a lightweight Go-based WebSocket server that doesn't store message history.
2. **Censorship Bypass**: Integrated support (via service stubs) for Xray/sing-box logic to dynamically negotiate and switch between VLESS/Shadowsocks configurations.
3. **Offline Mode**: A Bluetooth Low Energy (BLE) / Nearby Connections mesh network that relays messages locally device-to-device.
4. **Local-first Storage**: The server acts purely as a message broker. All history, media, and keys are stored securely in local SQLite databases.

## Architecture

The project is structured as a monorepo containing two main components:

- `/backend`: The central WebSocket broker written in Go.
  - Designed for a weak VPS environment (low memory footprint, stateless message routing).
  - Uses `gorilla/websocket` for real-time communication.
- `/client`: The frontend cross-platform application written in Flutter.
  - Supports Android 14+ and Windows Desktop.
  - Contains service interfaces for Network (WebSocket), Bypass (Xray/sing-box), and Bluetooth Mesh (BLE P2P).

## Getting Started

### Backend (Go)

1. Navigate to the backend folder:
   ```bash
   cd backend
   ```
2. Build and run locally:
   ```bash
   go build -o server .
   ./server
   ```
   The WebSocket server will start on port `8080`.

3. **Deploy via Docker**:
   Build the minimal footprint scratch image:
   ```bash
   docker build -t resilient-broker .
   docker run -p 8080:8080 resilient-broker
   ```

### Client (Flutter)

1. Ensure Flutter is installed and set up correctly.
2. Navigate to the client folder:
   ```bash
   cd client
   ```
3. Get dependencies:
   ```bash
   flutter pub get
   ```
4. Run the application:
   ```bash
   flutter run
   ```

## Development Roadmap

The current state is the foundational architecture. The next major components to implement are:

- [ ] Implementing the true BLE Mesh using `flutter_nearby_connections` or similar libraries.
- [ ] Integrating the `sing-box` or `xray-core` libraries via method channels for bypassing censorship.
- [ ] Setting up the local SQLite database (`sqflite`) and integrating end-to-end encryption (e.g., using `libsodium` or the Signal protocol).

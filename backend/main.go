package main

import (
	"log"
	"net/http"
	"sync"

	"github.com/gorilla/websocket"
)

// Message struct defines the JSON structure for incoming/outgoing messages
type Message struct {
	SenderID   string `json:"sender_id"`
	ReceiverID string `json:"receiver_id"`
	Content    string `json:"content"`
	Type       string `json:"type"` // e.g., "text", "auth"
}

// Client represents a connected WebSocket client
type Client struct {
	ID   string
	Conn *websocket.Conn
	Send chan Message
}

// Server holds the active clients and handles routing
type Server struct {
	sync.RWMutex
	Clients map[string]*Client
}

// upgrader configures WebSocket connection settings
var upgrader = websocket.Upgrader{
	CheckOrigin: func(r *http.Request) bool {
		return true // Allow all origins for now
	},
}

// writePump pumps messages from the hub to the websocket connection.
func (c *Client) writePump(s *Server) {
	defer func() {
		c.Conn.Close()
	}()
	for {
		msg, ok := <-c.Send
		if !ok {
			// The hub closed the channel.
			c.Conn.WriteMessage(websocket.CloseMessage, []byte{})
			return
		}

		err := c.Conn.WriteJSON(msg)
		if err != nil {
			log.Printf("Error writing message to %s: %v", c.ID, err)

			s.Lock()
			delete(s.Clients, c.ID)
			s.Unlock()
			return
		}
	}
}

// handleConnections upgrades the HTTP connection to WebSocket and manages the client lifecycle
func (s *Server) handleConnections(w http.ResponseWriter, r *http.Request) {
	ws, err := upgrader.Upgrade(w, r, nil)
	if err != nil {
		log.Printf("Upgrade error: %v", err)
		return
	}

	var clientID string

	// Wait for the first message to identify the client (auth/registration)
	var authMsg Message
	err = ws.ReadJSON(&authMsg)
	if err != nil {
		log.Printf("Error reading initial message: %v", err)
		ws.Close()
		return
	}

	if authMsg.Type == "auth" && authMsg.SenderID != "" {
		clientID = authMsg.SenderID

		client := &Client{
			ID:   clientID,
			Conn: ws,
			Send: make(chan Message, 256), // Buffered channel for outbound messages
		}

		s.Lock()
		s.Clients[clientID] = client
		s.Unlock()

		log.Printf("Client connected: %s", clientID)

		// Start the write pump for this client
		go client.writePump(s)

	} else {
		log.Println("Invalid auth message, closing connection")
		ws.Close()
		return
	}

	// Message handling loop (read pump)
	defer func() {
		s.Lock()
		if client, ok := s.Clients[clientID]; ok {
			close(client.Send)
			delete(s.Clients, clientID)
		}
		s.Unlock()
		ws.Close()
		log.Printf("Client %s disconnected", clientID)
	}()

	for {
		var msg Message
		err := ws.ReadJSON(&msg)
		if err != nil {
			log.Printf("Client %s read error: %v", clientID, err)
			break
		}

		// Route the message if it's not an auth message
		if msg.Type != "auth" {
			s.routeMessage(msg)
		}
	}
}

// routeMessage sends the message to the intended recipient via their Send channel
func (s *Server) routeMessage(msg Message) {
	s.RLock()
	receiver, ok := s.Clients[msg.ReceiverID]
	s.RUnlock()

	if ok {
		// Send message to receiver's channel non-blocking to prevent locking up if the client is slow
		select {
		case receiver.Send <- msg:
			log.Printf("Routed message from %s to %s", msg.SenderID, msg.ReceiverID)
		default:
			log.Printf("Receiver %s channel full, dropping message from %s", msg.ReceiverID, msg.SenderID)
		}
	} else {
		log.Printf("Receiver %s not found. Message from %s dropped.", msg.ReceiverID, msg.SenderID)
		// NOTE: In a real P2P resilient network, you might want to queue it or rely on the client's local DB retry logic.
		// For this basic broker, we don't store history.
	}
}

func main() {
	server := &Server{
		Clients: make(map[string]*Client),
	}

	http.HandleFunc("/ws", server.handleConnections)

	port := ":8080"
	log.Printf("Starting WebSocket server on %s", port)

	err := http.ListenAndServe(port, nil)
	if err != nil {
		log.Fatalf("Server failed to start: %v", err)
	}
}

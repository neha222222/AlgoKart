#!/usr/bin/env python3
"""
TCP Chat Client
Simple client for testing the chat server
"""

import socket
import threading
import sys


class ChatClient:
    """Simple chat client"""
    
    def __init__(self, host='localhost', port=4000):
        self.host = host
        self.port = port
        self.socket = None
        self.running = False
    
    def connect(self):
        """Connect to the chat server."""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.running = True
            print(f"Connected to {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False
    
    def receive_messages(self):
        """Receive messages from server"""
        while self.running:
            try:
                data = self.socket.recv(4096)
                if not data:
                    print("\n[Disconnected from server]")
                    self.running = False
                    break
                
                message = data.decode('utf-8').strip()
                if message:
                    print(f"\r{message}")
                    print("> ", end="", flush=True)
                    
            except Exception as e:
                if self.running:
                    print(f"\n[Error: {e}]")
                break
    
    def send_message(self, message):
        """Send a message to the server."""
        try:
            self.socket.sendall((message + '\n').encode('utf-8'))
            return True
        except Exception as e:
            print(f"Error sending: {e}")
            return False
    
    def start(self, username):
        """Start the chat client."""
        if not self.connect():
            return
        
        # Start receiver thread
        receiver = threading.Thread(target=self.receive_messages, daemon=True)
        receiver.start()
        
        # Wait for welcome message
        import time
        time.sleep(0.1)
        
        # Send login
        print(f"Logging in as {username}...")
        self.send_message(f"LOGIN {username}")
        
        # Wait for login response
        time.sleep(0.2)
        
        print("\nCommands:")
        print("  MSG <text>         - Send message to all")
        print("  WHO                - List active users")
        print("  DM <user> <text>   - Send private message")
        print("  PING               - Test connection")
        print("  quit               - Exit")
        print()
        
        # Main input loop
        try:
            while self.running:
                try:
                    message = input("> ")
                    
                    if not message:
                        continue
                    
                    if message.lower() in ['quit', 'exit']:
                        break
                    
                    if not self.send_message(message):
                        break
                        
                except EOFError:
                    break
                except KeyboardInterrupt:
                    print()
                    break
        finally:
            self.close()
    
    def close(self):
        """Close the connection."""
        self.running = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        print("Disconnected.")


def main():
    """Entry point for test client."""
    if len(sys.argv) < 2:
        print("Usage: python test_client.py <username> [host] [port]")
        print("Example: python test_client.py Alice")
        print("         python test_client.py Bob localhost 4000")
        sys.exit(1)
    
    username = sys.argv[1]
    host = sys.argv[2] if len(sys.argv) > 2 else 'localhost'
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 4000
    
    client = ChatClient(host, port)
    client.start(username)


if __name__ == '__main__':
    main()


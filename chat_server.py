#!/usr/bin/env python3
"""
TCP Chat Server
Multi-client chat server using raw TCP sockets
"""

import socket
import threading
import time
import os

DEFAULT_PORT = 4000
HOST = '0.0.0.0'
MAX_CLIENTS = 10
BUFFER_SIZE = 4096
IDLE_TIMEOUT = 60


class ChatServer:
    """TCP chat server with multi-client support"""
    
    def __init__(self, port=DEFAULT_PORT):
        self.port = port
        self.host = HOST
        self.server_socket = None
        self.clients = {}
        self.clients_lock = threading.Lock()
        self.running = False
        
    def start(self):
        """Initialize and start the TCP server"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(MAX_CLIENTS)
        
        self.running = True
        
        print(f"[SERVER] Chat server started on {self.host}:{self.port}")
        print(f"[SERVER] Waiting for connections... (Max: {MAX_CLIENTS} clients)")
        
        # Start idle timeout checker in background
        timeout_thread = threading.Thread(target=self._check_idle_timeouts, daemon=True)
        timeout_thread.start()
        
        try:
            while self.running:
                try:
                    client_socket, client_address = self.server_socket.accept()
                    print(f"[SERVER] New connection from {client_address}")
                    
                    client_thread = threading.Thread(
                        target=self._handle_client,
                        args=(client_socket, client_address),
                        daemon=True
                    )
                    client_thread.start()
                    
                except KeyboardInterrupt:
                    print("\n[SERVER] Shutting down...")
                    break
                except Exception as e:
                    print(f"[SERVER] Error accepting connection: {e}")
                    
        finally:
            self.shutdown()
    
    def _handle_client(self, client_socket, client_address):
        """Handle individual client connection"""
        username = None
        
        try:
            self._send_to_client(client_socket, "Welcome! Please login with: LOGIN <username>")
            
            username = self._handle_login(client_socket, client_address)
            if not username:
                client_socket.close()
                return
            
            with self.clients_lock:
                self.clients[username] = {
                    'socket': client_socket,
                    'address': client_address,
                    'last_activity': time.time()
                }
            
            print(f"[SERVER] {username} logged in from {client_address}")
            
            while self.running:
                try:
                    data = client_socket.recv(BUFFER_SIZE)
                    
                    if not data:
                        break
                    
                    message = data.decode('utf-8').strip()
                    
                    if not message:
                        continue
                    
                    with self.clients_lock:
                        if username in self.clients:
                            self.clients[username]['last_activity'] = time.time()
                    
                    self._process_message(username, message)
                    
                except socket.timeout:
                    continue
                except Exception as e:
                    print(f"[SERVER] Error handling {username}: {e}")
                    break
                    
        except Exception as e:
            print(f"[SERVER] Error in client handler: {e}")
            
        finally:
            self._handle_disconnect(username, client_socket)
    
    def _handle_login(self, client_socket, client_address):
        """Handle login flow"""
        try:
            client_socket.settimeout(30.0)
            
            data = client_socket.recv(BUFFER_SIZE)
            if not data:
                return None
            
            message = data.decode('utf-8').strip()
            parts = message.split(maxsplit=1)
            
            if len(parts) != 2 or parts[0] != 'LOGIN':
                self._send_to_client(client_socket, "ERR invalid-command")
                return None
            
            username = parts[1].strip()
            
            if not username or len(username) > 20:
                self._send_to_client(client_socket, "ERR invalid-username")
                return None
            
            with self.clients_lock:
                if username in self.clients:
                    self._send_to_client(client_socket, "ERR username-taken")
                    return None
            
            self._send_to_client(client_socket, "OK")
            client_socket.settimeout(None)
            
            return username
            
        except Exception as e:
            print(f"[SERVER] Login error from {client_address}: {e}")
            return None
    
    def _process_message(self, username, message):
        """Process different message types"""
        parts = message.split(maxsplit=1)
        command = parts[0].upper()
        
        if command == 'MSG':
            if len(parts) < 2:
                return
            
            text = parts[1]
            broadcast_msg = f"MSG {username} {text}"
            self._broadcast(broadcast_msg, exclude=username)
            
            with self.clients_lock:
                if username in self.clients:
                    self._send_to_client(self.clients[username]['socket'], broadcast_msg)
        
        elif command == 'WHO':
            with self.clients_lock:
                for user in self.clients.keys():
                    self._send_to_client(
                        self.clients[username]['socket'],
                        f"USER {user}"
                    )
        
        elif command == 'DM':
            if len(parts) < 2:
                return
            
            dm_parts = parts[1].split(maxsplit=1)
            if len(dm_parts) < 2:
                return
            
            target_user = dm_parts[0]
            dm_text = dm_parts[1]
            
            with self.clients_lock:
                if target_user in self.clients:
                    self._send_to_client(
                        self.clients[target_user]['socket'],
                        f"DM {username} {dm_text}"
                    )
                    self._send_to_client(
                        self.clients[username]['socket'],
                        f"DM {username} -> {target_user}: {dm_text}"
                    )
                else:
                    self._send_to_client(
                        self.clients[username]['socket'],
                        f"ERR user-not-found"
                    )
        
        elif command == 'PING':
            with self.clients_lock:
                if username in self.clients:
                    self._send_to_client(self.clients[username]['socket'], "PONG")
        
        else:
            with self.clients_lock:
                if username in self.clients:
                    self._send_to_client(
                        self.clients[username]['socket'],
                        "ERR unknown-command"
                    )
    
    def _broadcast(self, message, exclude=None):
        """Send message to all connected clients"""
        with self.clients_lock:
            for username, client_info in self.clients.items():
                if username != exclude:
                    self._send_to_client(client_info['socket'], message)
    
    def _send_to_client(self, client_socket, message):
        """Send message to a specific client"""
        try:
            client_socket.sendall((message + '\n').encode('utf-8'))
        except Exception as e:
            print(f"[SERVER] Error sending message: {e}")
    
    def _handle_disconnect(self, username, client_socket):
        """Clean up when client disconnects"""
        try:
            client_socket.close()
        except:
            pass
        
        if username:
            with self.clients_lock:
                if username in self.clients:
                    del self.clients[username]
            
            self._broadcast(f"INFO {username} disconnected")
            print(f"[SERVER] {username} disconnected")
    
    def _check_idle_timeouts(self):
        """Check for idle clients and disconnect them"""
        while self.running:
            time.sleep(10)
            
            current_time = time.time()
            disconnected = []
            
            with self.clients_lock:
                for username, client_info in list(self.clients.items()):
                    idle_time = current_time - client_info['last_activity']
                    
                    if idle_time > IDLE_TIMEOUT:
                        disconnected.append(username)
            
            for username in disconnected:
                print(f"[SERVER] {username} timed out (idle for {IDLE_TIMEOUT}s)")
                with self.clients_lock:
                    if username in self.clients:
                        client_socket = self.clients[username]['socket']
                        self._send_to_client(client_socket, "INFO connection-timeout")
                        self._handle_disconnect(username, client_socket)
    
    def shutdown(self):
        """Gracefully shutdown the server"""
        self.running = False
        
        with self.clients_lock:
            for username, client_info in list(self.clients.items()):
                try:
                    self._send_to_client(client_info['socket'], "INFO server-shutdown")
                    client_info['socket'].close()
                except:
                    pass
            self.clients.clear()
        
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        
        print("[SERVER] Server shutdown complete")


def main():
    port = int(os.environ.get('CHAT_PORT', DEFAULT_PORT))
    
    print("=" * 60)
    print("TCP Chat Server")
    print("=" * 60)
    print(f"Starting on port {port}...")
    print()
    
    server = ChatServer(port=port)
    
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Received interrupt signal")
    finally:
        server.shutdown()


if __name__ == '__main__':
    main()


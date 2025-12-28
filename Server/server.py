import socket
import threading
import logging
from datetime import datetime
from typing import Dict, Optional
from encryption import MessageEncryption
from db_manager import DBManager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ChatServer:
    def __init__(self, host: str = '0.0.0.0', port: int = 5555):
        self.host = host
        self.port = port
        self.server_socket: Optional[socket.socket] = None
        self.clients: Dict[str, socket.socket] = {}  # username: socket
        self.clients_lock = threading.Lock()
        self.encryption = MessageEncryption()
        self.running = False
        self.db_manager = DBManager()

    def start(self):
        """Start the server and listen for connections."""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(100)
            self.running = True
            
            logging.info(f"ChatX Server started on {self.host}:{self.port}")
            
            # Start admin command thread
            threading.Thread(target=self._monitor_terminal_input, daemon=True).start()
            
            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()
                    threading.Thread(
                        target=self._handle_client,
                        args=(client_socket, address),
                        daemon=True
                    ).start()
                except OSError:
                    if self.running:
                        logging.error("Socket accept error.")
                    break
                    
        except Exception as e:
            logging.critical(f"Server startup failed: {e}")
        finally:
            self.stop()

    def stop(self):
        """Gracefully stop the server."""
        if not self.running:
            return
            
        self.running = False
        logging.info("Stopping server...")
        
        with self.clients_lock:
            for user, sock in self.clients.items():
                try:
                    sock.close()
                except OSError:
                    pass
            self.clients.clear()
        
        if self.server_socket:
            try:
                self.server_socket.close()
            except OSError:
                pass
        logging.info("Server stopped.")

    def _handle_client(self, client_socket: socket.socket, address):
        """Main handler for a connected client."""
        username = None
        try:
            client_socket.settimeout(10.0) # Auth timeout
            username = self._authenticate_client(client_socket, address)
            
            if not username:
                return # Auth failed, socket already closed inside helper
            
            client_socket.settimeout(None) # Remove timeout for chat
            self._register_client_connection(username, client_socket, address)
            
            # Main Message Loop
            self._message_listener(client_socket, username)

        except Exception as e:
            logging.error(f"Error handling client {address}: {e}")
        finally:
            self._disconnect_client(username, client_socket)

    def _authenticate_client(self, client_socket: socket.socket, address) -> Optional[str]:
        """Handle the Login/Register handshake."""
        while True:
            try:
                encrypted_data = client_socket.recv(4096).decode()
                if not encrypted_data: break
                
                plain_data = self.encryption.decrypt(encrypted_data)
                if not plain_data: break # Decryption failed
                
                parts = plain_data.split('|')
                if not parts or parts[0] != "AUTH": break
                
                action, user, pwd = parts[1], parts[2], parts[3]
                
                success, msg = False, ""
                if action == "REGISTER":
                    success, msg = self.db_manager.register_user(user, pwd)
                elif action == "LOGIN":
                    # Kick existing session if active
                    self._kick_user_if_active(user)
                    success, msg = self.db_manager.authenticate_user(user, pwd)
                
                # Send Response
                response = f"AUTH_RESPONSE|{'SUCCESS' if success else 'FAIL'}|{msg}"
                self._send_encrypted(client_socket, response)
                
                if success:
                    return user
                    
            except (socket.timeout, IndexError, ValueError):
                break
        
        client_socket.close()
        return None

    def _message_listener(self, client_socket: socket.socket, username: str):
        """Listen for incoming chat messages."""
        buffer = ""
        while self.running:
            try:
                chunk = client_socket.recv(4096).decode()
                if not chunk: break
                buffer += chunk
                
                while '\n' in buffer:
                    message_str, buffer = buffer.split('\n', 1)
                    decrypted = self.encryption.decrypt(message_str)
                    if decrypted:
                        self._process_message(username, decrypted, client_socket)
            except OSError:
                break

    def _process_message(self, sender: str, data: str, client_socket: socket.socket):
        """Parse and route a valid message."""
        parts = data.split('|', 4)
        if len(parts) < 5: return
        
        msg_type, timestamp, _, receiver, content = parts
        
        if msg_type == "TYPING":
            self.broadcast_message(f"TYPING|{sender}|{content}", sender)
            return

        if msg_type == "MSG":
            self.db_manager.save_message(sender, receiver, content, timestamp)
            
            full_msg = f"MSG|{timestamp}|{sender}|{receiver}|{content}"
            if receiver == "ALL":
                self.broadcast_message(full_msg, sender)
            else:
                if self.send_private_message(full_msg, receiver):
                    # Echo back to sender so they know it sent
                    self._send_encrypted(client_socket, full_msg)

    def _kick_user_if_active(self, username: str):
        with self.clients_lock:
            if username in self.clients:
                logging.info(f"Kicking active session for {username}")
                try:
                    self.clients[username].close()
                    del self.clients[username]
                except OSError:
                    pass

    def _register_client_connection(self, username: str, sock: socket.socket, address):
        with self.clients_lock:
            self.clients[username] = sock
        
        logging.info(f"{username} connected from {address}")
        
        # 1. Send History
        history = self.db_manager.get_previous_messages(username)
        for sender, receiver, msg, time in history:
            self._send_encrypted(sock, f"MSG|{time}|{sender}|{receiver}|{msg}")
            
        # 2. Announce Join
        now = datetime.now().strftime("%Y/%m/%d %H:%M:%S")
        self.broadcast_message(f"SYSTEM|{now}|SERVER|ALL|{username} joined", username)
        
        # 3. Update User List
        self._broadcast_user_list()

    def _disconnect_client(self, username: Optional[str], sock: socket.socket):
        sock.close()
        if username:
            with self.clients_lock:
                if username in self.clients:
                    del self.clients[username]
            
            logging.info(f"{username} disconnected")
            now = datetime.now().strftime("%Y/%m/%d %H:%M:%S")
            self.broadcast_message(f"SYSTEM|{now}|SERVER|ALL|{username} left", username)
            self._broadcast_user_list()

    def broadcast_message(self, message: str, exclude_user: str = None):
        """Send a message to everyone (optionally excluding one user)."""
        encrypted = self.encryption.encrypt(message)
        encoded = encrypted.encode() + b'\n'
        
        with self.clients_lock:
            for user, sock in self.clients.items():
                try:
                    sock.send(encoded)
                except OSError:
                    pass

    def send_private_message(self, message: str, receiver: str) -> bool:
        with self.clients_lock:
            if receiver in self.clients:
                try:
                    self._send_encrypted(self.clients[receiver], message)
                    return True
                except OSError:
                    pass
        return False

    def _broadcast_user_list(self):
        with self.clients_lock:
            users = ",".join(self.clients.keys())
        self.broadcast_message(f"USER_LIST|{users}")

    def _send_encrypted(self, sock: socket.socket, message: str):
        encrypted = self.encryption.encrypt(message)
        sock.send(encrypted.encode() + b'\n')

    def _monitor_terminal_input(self):
        while self.running:
            try:
                cmd = input()
                if cmd.strip().lower() in ['q', 'quit', 'exit']:
                    self.stop()
            except:
                break
    def _authenticate_client(self, client_socket: socket.socket, address) -> Optional[str]:
        """Handle the Login/Register handshake with proper buffering."""
        buffer = ""
        while True:
            try:
                # FIXED: Buffer loop to handle split packets properly
                chunk = client_socket.recv(4096).decode()
                if not chunk: break
                buffer += chunk
                
                if '\n' in buffer:
                    encrypted_data, buffer = buffer.split('\n', 1)
                    
                    plain_data = self.encryption.decrypt(encrypted_data)
                    if not plain_data: 
                        logging.error(f"Auth decryption failed for {address}")
                        continue # Skip invalid garbage
                    
                    parts = plain_data.split('|')
                    if not parts or parts[0] != "AUTH": break
                    
                    action, user, pwd = parts[1], parts[2], parts[3]
                    
                    success, msg = False, ""
                    if action == "REGISTER":
                        success, msg = self.db_manager.register_user(user, pwd)
                    elif action == "LOGIN":
                        self._kick_user_if_active(user)
                        success, msg = self.db_manager.authenticate_user(user, pwd)
                    
                    # Send Response
                    response = f"AUTH_RESPONSE|{'SUCCESS' if success else 'FAIL'}|{msg}"
                    self._send_encrypted(client_socket, response)
                    
                    if success:
                        return user
                    # If fail, loop continues to allow retry or client disconnect
                    
            except (socket.timeout, IndexError, ValueError) as e:
                logging.error(f"Auth Error: {e}")
                break
        
        client_socket.close()
        return None

    def _send_encrypted(self, sock: socket.socket, message: str):
        encrypted = self.encryption.encrypt(message)
        if encrypted:
            try:
                # FIXED: Use sendall to ensure complete transmission
                sock.sendall(encrypted.encode() + b'\n')
            except OSError as e:
                logging.error(f"Send error: {e}")

if __name__ == "__main__":
    server = ChatServer()
    try:
        server.start()
    except KeyboardInterrupt:
        server.stop()
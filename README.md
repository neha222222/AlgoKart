# TCP Chat Server

A lightweight, real-time TCP chat server built from scratch using only Python's standard library. Supports multiple concurrent users, private messaging, and idle timeout management.

## Features

### Core Features
- TCP socket server (no HTTP, no database)
- Multi-client support (10+ concurrent users)
- Username-based login system
- Real-time message broadcasting
- Disconnect notifications
- Configurable port via environment variable

### Bonus Features
- **WHO**: List all active users
- **DM**: Private direct messages between users
- **PING/PONG**: Heartbeat for connection testing
- **Idle Timeout**: Auto-disconnect after 60 seconds of inactivity

### DEMO

https://github.com/user-attachments/assets/7f22ca98-4b4b-4503-b717-39e7592a6681

## Requirements

- Python 3.6 or higher

## Quick Start

### 1. Start the Server

```bash
# Default port (4000)
python3 chat_server.py

# Custom port via environment variable
CHAT_PORT=5000 python3 chat_server.py
```

### 2. Connect Clients

You have three options to connect:

#### Option A: Using the Test Client (Recommended)
```bash
# Terminal 1
python3 test_client.py Alice

# Terminal 2
python3 test_client.py Bob

# Terminal 3
python3 test_client.py Charlie
```

#### Option B: Using netcat (nc)
```bash
nc localhost 4000
```

#### Option C: Using telnet
```bash
telnet localhost 4000
```

## Protocol Documentation

### Login Flow

When you connect, you must first login:

```
Client sends:  LOGIN <username>
Server reply:  OK               (success)
           or: ERR username-taken
           or: ERR invalid-username
```

**Example:**
```
> LOGIN Alice
< OK
```

### Commands

#### 1. Send Message (MSG)

Broadcast a message to all connected users.

```
MSG <text>
```

**Example:**
```
> MSG Hello everyone!
< MSG Alice Hello everyone!    (broadcasted to all)
```

#### 2. List Users (WHO)

See all currently connected users.

```
WHO
```

**Example:**
```
> WHO
< USER Alice
< USER Bob
< USER Charlie
```

#### 3. Private Message (DM)

Send a private message to a specific user.

```
DM <username> <text>
```

**Example:**
```
> DM Bob Hey, how are you?
< DM Alice -> Bob: Hey, how are you?    (confirmation)

Bob receives:
< DM Alice Hey, how are you?
```

#### 4. Heartbeat (PING)

Check if the connection is alive.

```
PING
```

**Example:**
```
> PING
< PONG
```

### Server Notifications

The server sends INFO messages for various events:

```
INFO <username> disconnected       (user left)
INFO connection-timeout            (you were idle)
INFO server-shutdown               (server is closing)
```

### Error Messages

```
ERR username-taken         
ERR invalid-username       
ERR invalid-command        
ERR user-not-found         
ERR unknown-command        
```

## Example Interaction

### Terminal 1 (Alice)

```bash
$ python3 test_client.py Alice
Connected to localhost:4000
Logging in as Alice...

Commands:
  MSG <text>         - Send message to all
  WHO                - List active users
  DM <user> <text>   - Send private message
  PING               - Test connection
  quit               - Exit

> MSG Hi everyone! 
MSG Alice Hi everyone! 
> WHO
USER Alice
USER Bob
> DM Bob Want to grab coffee?
DM Alice -> Bob: Want to grab coffee?
DM Bob Sure! Let's go 
```

### Terminal 2 (Bob)

```bash
$ python3 test_client.py Bob
Connected to localhost:4000
Logging in as Bob...

> MSG Alice Hi everyone! 
MSG Hello Alice!
> DM Alice Want to grab coffee?
DM Alice Sure! Let's go 
DM Bob Sure! Let's go 
```

### Terminal 3 (Observing disconnect)

When Alice disconnects:
```
INFO Alice disconnected
```

## Architecture & Design Choices

### Threading Model

**One thread per client connection**

**Pros:**
- Simple to implement and understand
- Isolated execution flow per client
- Good for moderate load (10-100 clients)
- Each client can block without affecting others

**Cons:**
- Memory overhead (~8MB per thread)
- Context switching overhead with many threads
- Not ideal for 1000+ connections

**Alternative:**
- More scalable (handles 1000+ connections)
- Single-threaded, lower memory footprint
- Steeper learning curve, harder to debug

### Shared State Management

**Challenge:** Multiple threads accessing `clients` dictionary simultaneously.

**Solution:** Threading lock (`threading.Lock()`)

```python
with self.clients_lock:
    # Critical section - only one thread at a time
    self.clients[username] = {...}
```

**Why it matters:** Without locks, you get race conditions:
- Thread A reads clients dict
- Thread B modifies clients dict
- Thread A operates on stale data → crash or corruption

### Socket Options

```python
socket.SO_REUSEADDR = 1
```

**Why:** Allows immediate port reuse after server restart. Without this, OS keeps port in TIME_WAIT state for around ~60 seconds.

### Idle Timeout

**Implementation:** Background thread checks activity every 10 seconds.

**Why separate thread:**
- Doesn't block message handling
- Centralized timeout logic
- Efficient (one thread for all clients)

## Testing

### Manual Testing with nc

```bash
# Terminal 1: Start server
python3 chat_server.py

# Terminal 2: Client 1
nc localhost 4000
LOGIN Alice
OK
MSG Hello!

# Terminal 3: Client 2
nc localhost 4000
LOGIN Bob
OK
MSG Hi Alice!

# Client 1 sees:
MSG Bob Hi Alice!
```

### Test Scenarios

1. **Multiple Clients**: Open 5+ terminals, all should receive broadcasts
2. **Username Conflict**: Login as same user twice → should see `ERR username-taken`
3. **Disconnect**: Close one client → others see `INFO <user> disconnected`
4. **Private Messages**: `DM <user> <text>` → only target receives it
5. **Idle Timeout**: Connect and wait 60+ seconds without sending anything
6. **WHO Command**: Login multiple users, run `WHO` to see all

## Performance Characteristics

### Capacity
- **Tested:** 20 concurrent clients
- **Theoretical max:** ~1000 threads-
- **Recommended:** < 100 clients for production use

### Latency
- Message broadcast: < 10ms (local network)
- Login processing: < 1ms

### Bottlenecks
1. **Thread creation overhead** (solve with thread pool)
2. **Lock contention** on clients dict (solve with read-write lock)
3. **Broadcasting** scales O(n) with client count (solve with pub-sub)

## Code Structure

```
chat_server.py
├── ChatServer class
│   ├── __init__()              # Initialize server
│   ├── start()                 
│   ├── _handle_client()        # Per-client thread
│   ├── _handle_login()         # Login validation
│   ├── _process_message()      # Command routing
│   ├── _broadcast()            # Send to all clients
│   ├── _send_to_client()      
│   ├── _handle_disconnect()    # Cleanup on disconnect
│   ├── _check_idle_timeouts()  # Background timeout checker
│   └── shutdown()              # Graceful shutdown
└── main()                      # Entry point

test_client.py
├── ChatClient class
│   ├── connect()               # TCP connection
│   ├── receive_messages()      
│   ├── send_message()          
│   └── start()                 # Main loop
└── main()                      # Entry point
```

## Deployment

### Local Network

```bash
# Find your local IP
ifconfig | grep "inet " | grep -v 127.0.0.1

# Start server
python3 chat_server.py

# Clients connect using your IP
nc 192.168.1.100 4000
```

### Cloud Deployment (AWS/GCP or DigitalOcean)

```bash
# SSH into server
ssh user@your-server-ip

# Upload code
scp chat_server.py user@your-server-ip:~/

# Run server
python3 chat_server.py

# Open firewall port 4000
# AWS: Add inbound rule in Security Group
# GCP: Create firewall rule
# DigitalOcean: Add firewall rule

# Connect from anywhere
nc your-server-ip 4000
```

### Using systemd (Auto-start on boot)

Create `/etc/systemd/system/chatserver.service`:

```ini
[Unit]
Description=TCP Chat Server
After=network.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/home/youruser
ExecStart=/usr/bin/python3 /home/youruser/chat_server.py
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable chatserver
sudo systemctl start chatserver
sudo systemctl status chatserver
```

## Troubleshooting

### "Address already in use"
```bash
# Find process using port 4000
lsof -i :4000

# Kill it
kill -9 <PID>

```

### "Connection refused"
- Check if server is running: `ps aux | grep chat_server`
- Check firewall: `sudo ufw status`
- Verify port: `netstat -an | grep 4000`

### "Username taken" error
- Someone is already using that username
- Choose a different one

### Messages not appearing
- Check if you're logged in (sent LOGIN command)
- Verify network connectivity
- Check server logs


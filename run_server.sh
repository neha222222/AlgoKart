#!/bin/bash
# Simple script to run the chat server with optional port configuration

PORT=${CHAT_PORT:-4000}

echo "=========================================="
echo "Starting TCP Chat Server on port $PORT"
echo "=========================================="
echo ""
echo "To stop the server, press Ctrl+C"
echo ""

python3 chat_server.py


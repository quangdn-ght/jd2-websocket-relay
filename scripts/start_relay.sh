#!/bin/bash
# Start JDownloader WebSocket Relay Server

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR" || exit 1

echo "🌐 Starting JDownloader WebSocket Relay Server..."
echo "📁 Project directory: $PROJECT_DIR"

# Check if .env file exists
if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo "⚠️  Warning: .env file not found. Using default configuration."
    echo "💡 Tip: Copy .env.example to .env and customize it."
fi

# Check if virtual environment exists
if [ -d "$PROJECT_DIR/venv" ]; then
    echo "🐍 Activating virtual environment..."
    source "$PROJECT_DIR/venv/bin/activate"
elif [ -d "$PROJECT_DIR/.venv" ]; then
    echo "🐍 Activating virtual environment..."
    source "$PROJECT_DIR/.venv/bin/activate"
else
    echo "⚠️  No virtual environment found. Using system Python."
fi

# Check if dependencies are installed
if ! python -c "import fastapi" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip install -r "$PROJECT_DIR/requirements.txt"
fi

# Start the relay server
echo ""
echo "🚀 Launching relay server..."
echo ""

python "$PROJECT_DIR/src/relay/relay_server.py"

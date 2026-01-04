#!/bin/bash
# Start JDownloader Local Controller Client

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR" || exit 1

echo "🖥️  Starting JDownloader Local Controller Client..."
echo "📁 Project directory: $PROJECT_DIR"

# Load configuration from .env if it exists
if [ -f "$PROJECT_DIR/.env" ]; then
    echo "📝 Loading configuration from .env..."
    export $(grep -v '^#' "$PROJECT_DIR/.env" | xargs)
else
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
if ! python -c "import websockets" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip install -r "$PROJECT_DIR/requirements.txt"
fi

# Get configuration from environment or use defaults
RELAY_URL="${RELAY_URL:-ws://localhost:8080}"
CONTROLLER_ID="${CONTROLLER_ID}"
CONTROLLER_NAME="${CONTROLLER_NAME}"

# Check if CONTROLLER_ID is set
if [ -z "$CONTROLLER_ID" ]; then
    echo ""
    echo "❌ Error: CONTROLLER_ID is not set"
    echo ""
    echo "Please set CONTROLLER_ID in your .env file or as an environment variable:"
    echo "  export CONTROLLER_ID=my-controller-1"
    echo ""
    echo "Or run with command line argument:"
    echo "  $0 --controller-id=my-controller-1"
    echo ""
    exit 1
fi

# Build command
CMD="python $PROJECT_DIR/src/client/controller_client.py --relay $RELAY_URL --controller-id $CONTROLLER_ID"

# Add name if set
if [ -n "$CONTROLLER_NAME" ]; then
    CMD="$CMD --name \"$CONTROLLER_NAME\""
fi

# Start the controller client
echo ""
echo "🚀 Launching controller client..."
echo "   Relay: $RELAY_URL"
echo "   Controller ID: $CONTROLLER_ID"
if [ -n "$CONTROLLER_NAME" ]; then
    echo "   Name: $CONTROLLER_NAME"
fi
echo ""

eval $CMD

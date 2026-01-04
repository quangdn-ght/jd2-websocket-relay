#!/usr/bin/env python3
"""
Connection test script for JDownloader WebSocket Relay

Tests the complete chain: Client → Relay → Controller → JDownloader

Usage:
    python scripts/test_connection.py --relay ws://localhost:8080 --controller-id test-controller
"""
import asyncio
import json
import sys
import argparse
import time
from typing import Optional
import websockets


class Colors:
    """ANSI color codes"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


def print_success(msg):
    print(f"{Colors.GREEN}✓{Colors.RESET} {msg}")


def print_error(msg):
    print(f"{Colors.RED}✗{Colors.RESET} {msg}")


def print_info(msg):
    print(f"{Colors.BLUE}ℹ{Colors.RESET} {msg}")


def print_warning(msg):
    print(f"{Colors.YELLOW}⚠{Colors.RESET} {msg}")


def print_header(msg):
    print(f"\n{Colors.BOLD}{msg}{Colors.RESET}")
    print("=" * 60)


class ConnectionTester:
    """Test relay and controller connections"""
    
    def __init__(self, relay_url: str, controller_id: str, timeout: int = 10):
        self.relay_url = relay_url
        self.controller_id = controller_id
        self.timeout = timeout
        self.ws = None
        self.responses = []
    
    async def test_relay_http(self):
        """Test relay HTTP endpoints"""
        print_header("Testing Relay HTTP Endpoints")
        
        import aiohttp
        
        # Extract base URL
        base_url = self.relay_url.replace('ws://', 'http://').replace('wss://', 'https://').split('/ws')[0]
        
        async with aiohttp.ClientSession() as session:
            # Test health endpoint
            try:
                async with session.get(f"{base_url}/health", timeout=self.timeout) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        print_success(f"Health check OK - {data['controllers']} controllers connected")
                    else:
                        print_error(f"Health check failed with status {resp.status}")
                        return False
            except Exception as e:
                print_error(f"Health check failed: {e}")
                return False
            
            # Test controllers endpoint
            try:
                async with session.get(f"{base_url}/controllers", timeout=self.timeout) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        print_success(f"Controllers endpoint OK - {len(data['controllers'])} controllers")
                        
                        # Check if our controller is connected
                        controller_ids = [c['controller_id'] for c in data['controllers']]
                        if self.controller_id in controller_ids:
                            print_success(f"Controller '{self.controller_id}' is connected")
                        else:
                            print_warning(f"Controller '{self.controller_id}' not found")
                            if controller_ids:
                                print_info(f"Available controllers: {', '.join(controller_ids)}")
                    else:
                        print_error(f"Controllers endpoint failed with status {resp.status}")
            except Exception as e:
                print_error(f"Controllers endpoint failed: {e}")
        
        return True
    
    async def test_websocket_connection(self):
        """Test WebSocket connection"""
        print_header("Testing WebSocket Connection")
        
        ws_url = f"{self.relay_url}/ws/client?controller_id={self.controller_id}"
        print_info(f"Connecting to: {ws_url}")
        
        try:
            self.ws = await asyncio.wait_for(
                websockets.connect(ws_url),
                timeout=self.timeout
            )
            print_success("WebSocket connection established")
            
            # Wait for welcome message
            welcome = await asyncio.wait_for(
                self.ws.recv(),
                timeout=self.timeout
            )
            
            welcome_data = json.loads(welcome)
            if welcome_data.get("type") == "welcome":
                print_success(f"Received welcome message")
                print_info(f"   Client ID: {welcome_data.get('client_id', 'N/A')[:20]}...")
                print_info(f"   Controller: {welcome_data.get('controller_id', 'N/A')}")
            else:
                print_warning(f"Unexpected message: {welcome_data}")
            
            return True
            
        except asyncio.TimeoutError:
            print_error(f"Connection timeout after {self.timeout}s")
            return False
        except websockets.exceptions.WebSocketException as e:
            print_error(f"WebSocket error: {e}")
            return False
        except Exception as e:
            print_error(f"Connection failed: {e}")
            return False
    
    async def send_command(self, action: str, params: dict = None):
        """Send command and wait for response"""
        if not self.ws:
            print_error("Not connected")
            return None
        
        command = {"action": action}
        if params:
            command.update(params)
        
        print_info(f"Sending command: {action}")
        
        try:
            await self.ws.send(json.dumps(command))
            
            # Wait for response
            response = await asyncio.wait_for(
                self.ws.recv(),
                timeout=self.timeout
            )
            
            response_data = json.loads(response)
            
            if response_data.get("success"):
                print_success(f"Command succeeded: {action}")
                if response_data.get("message"):
                    print_info(f"   {response_data['message']}")
            else:
                print_error(f"Command failed: {action}")
                if response_data.get("error"):
                    print_info(f"   Error: {response_data['error']}")
            
            return response_data
            
        except asyncio.TimeoutError:
            print_error(f"Command timeout: {action}")
            return None
        except Exception as e:
            print_error(f"Command error: {e}")
            return None
    
    async def test_jdownloader_commands(self):
        """Test JDownloader commands"""
        print_header("Testing JDownloader Commands")
        
        # Test connect
        response = await self.send_command("connect")
        if not response or not response.get("success"):
            print_warning("Could not connect to JDownloader")
            print_info("   Controller may not have JDownloader configured")
            return False
        
        device_name = response.get("device_name", "Unknown")
        print_success(f"Connected to JDownloader: {device_name}")
        
        # Test status
        await asyncio.sleep(1)
        response = await self.send_command("status")
        if response and response.get("success"):
            print_info(f"   Active downloads: {response.get('active_downloads', 0)}")
            print_info(f"   Total downloads: {response.get('total_downloads', 0)}")
            print_info(f"   Progress: {response.get('progress', 0):.1f}%")
        
        return True
    
    async def run_all_tests(self):
        """Run all tests"""
        print_header("JDownloader WebSocket Relay Connection Test")
        print_info(f"Relay URL: {self.relay_url}")
        print_info(f"Controller ID: {self.controller_id}")
        print_info(f"Timeout: {self.timeout}s")
        
        results = {
            "http": False,
            "websocket": False,
            "jdownloader": False
        }
        
        # Test HTTP endpoints
        results["http"] = await self.test_relay_http()
        
        if not results["http"]:
            print_error("\nHTTP tests failed. Cannot continue.")
            return results
        
        # Test WebSocket connection
        results["websocket"] = await self.test_websocket_connection()
        
        if not results["websocket"]:
            print_error("\nWebSocket connection failed. Cannot test JDownloader.")
            return results
        
        # Test JDownloader commands
        results["jdownloader"] = await self.test_jdownloader_commands()
        
        # Cleanup
        if self.ws:
            await self.ws.close()
        
        # Print summary
        print_header("Test Summary")
        
        for test_name, result in results.items():
            if result:
                print_success(f"{test_name.upper()}: PASS")
            else:
                print_error(f"{test_name.upper()}: FAIL")
        
        all_passed = all(results.values())
        
        if all_passed:
            print(f"\n{Colors.GREEN}{Colors.BOLD}✓ All tests passed!{Colors.RESET}\n")
        else:
            print(f"\n{Colors.RED}{Colors.BOLD}✗ Some tests failed{Colors.RESET}\n")
        
        return results


async def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="Test JDownloader WebSocket Relay connection"
    )
    parser.add_argument(
        "--relay",
        default="ws://localhost:8080",
        help="Relay server URL (default: ws://localhost:8080)"
    )
    parser.add_argument(
        "--controller-id",
        required=True,
        help="Controller ID to test"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=10,
        help="Timeout in seconds (default: 10)"
    )
    
    args = parser.parse_args()
    
    tester = ConnectionTester(
        relay_url=args.relay,
        controller_id=args.controller_id,
        timeout=args.timeout
    )
    
    try:
        results = await tester.run_all_tests()
        
        # Exit with appropriate code
        if all(results.values()):
            sys.exit(0)
        else:
            sys.exit(1)
    
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Test interrupted by user{Colors.RESET}")
        sys.exit(130)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""
Local Controller Client

Runs on the local NAS/server and connects to the cloud relay service.
Forwards commands from the relay to the local JDownloader instance.
"""
import asyncio
import json
import sys
import os
import time
from pathlib import Path

# Add parent directory to path to import jd_websocket_controller
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "jd2-controller" / "src"))

from jdownloader.jd_websocket_controller import JDownloaderWebSocketController

import websockets
from datetime import datetime


class LocalControllerClient:
    """Client that connects local JDownloader controller to cloud relay"""
    
    def __init__(self, relay_url: str, controller_id: str, name: str = None):
        self.relay_url = relay_url
        self.controller_id = controller_id
        self.name = name or controller_id
        self.jd_controller = JDownloaderWebSocketController()
        self.websocket = None
        self.connected_to_jd = False
        self.reconnect_attempts = 0
        self.max_reconnect_delay = 300  # 5 minutes max
        
    async def connect_to_relay(self):
        """Connect to the cloud relay server with retry logic"""
        ws_url = f"{self.relay_url}/ws/controller?controller_id={self.controller_id}&name={self.name}"
        
        print(f"🔌 Connecting to relay: {ws_url}")
        
        try:
            self.websocket = await websockets.connect(ws_url)
            print("✅ Connected to relay server")
            self.reconnect_attempts = 0
            
            # Receive welcome message
            welcome = await self.websocket.recv()
            print(f"📨 {welcome}")
            
            return True
        except Exception as e:
            print(f"❌ Failed to connect to relay: {e}")
            return False
    
    async def connect_with_retry(self):
        """Connect to relay with exponential backoff"""
        while True:
            if await self.connect_to_relay():
                return True
            
            # Calculate delay with exponential backoff
            delay = min(2 ** self.reconnect_attempts, self.max_reconnect_delay)
            self.reconnect_attempts += 1
            
            print(f"⏳ Retrying in {delay} seconds... (attempt {self.reconnect_attempts})")
            await asyncio.sleep(delay)
            
            # Reset after 10 attempts
            if self.reconnect_attempts >= 10:
                print("⚠️  Too many failed attempts. Resetting backoff...")
                self.reconnect_attempts = 0
    
    async def connect_to_jdownloader(self):
        """Connect to local JDownloader instance"""
        print("🔌 Connecting to local JDownloader...")
        
        result = await self.jd_controller.connect()
        
        if result.get("success"):
            self.connected_to_jd = True
            print(f"✅ Connected to JDownloader: {result.get('device_name')}")
            return True
        else:
            print(f"❌ Failed to connect to JDownloader: {result.get('error')}")
            return False
    
    async def process_command(self, command: dict) -> dict:
        """Process command from relay and execute on JDownloader"""
        action = command.get("action")
        
        if not self.connected_to_jd:
            return {
                "type": "error",
                "action": action,
                "success": False,
                "error": "Not connected to JDownloader",
                "timestamp": datetime.now().isoformat()
            }
        
        # Route command to appropriate controller method
        try:
            if action == "connect":
                result = await self.jd_controller.connect()
            elif action == "disconnect":
                result = await self.jd_controller.disconnect()
            elif action == "add_links":
                links = command.get("links", [])
                package_name = command.get("package_name")
                result = await self.jd_controller.add_links(links, package_name)
            elif action == "start":
                link_ids = command.get("link_ids")
                result = await self.jd_controller.start_downloads(link_ids)
            elif action == "pause":
                link_ids = command.get("link_ids")
                result = await self.jd_controller.pause_downloads(link_ids)
            elif action == "stop":
                result = await self.jd_controller.stop_downloads()
            elif action == "remove":
                link_ids = command.get("link_ids", [])
                package_ids = command.get("package_ids")
                result = await self.jd_controller.remove_links(link_ids, package_ids)
            elif action == "move_to_downloads":
                link_ids = command.get("link_ids")
                package_ids = command.get("package_ids")
                result = await self.jd_controller.move_to_downloads(link_ids, package_ids)
            elif action == "status":
                result = await self.jd_controller.get_download_status()
            elif action == "get_downloads":
                result = await self.jd_controller.get_downloads()
            elif action == "get_linkgrabber":
                result = await self.jd_controller.get_linkgrabber()
            else:
                result = {
                    "success": False,
                    "error": f"Unknown action: {action}"
                }
            
            # Add response metadata
            response = { with auto-reconnect"""
        while True:
            try:
                # Connect to relay
                if not await self.connect_with_retry():
                    print("❌ Failed to connect to relay")
                    await asyncio.sleep(10)
                    continue
                
                # Connect to JDownloader
                if not await self.connect_to_jdownloader():
                    print("⚠️  Warning: Not connected to JDownloader, will retry on commands")
                
                print("\n👂 Listening for commands from relay...")
                print("Press Ctrl+C to stop\n")
                
                # Main message loop
                while True:
                    # Receive command from relay
                    message = await self.websocket.recv()
                    
                    try:
                        command = json.loads(message)
                        
                        # Extract client_id for routing response
                        client_id = command.get("_client_id")
                        action = command.get("action", "unknown")
                        
                        print(f"📥 Received command: {action} (client: {client_id[:8] if client_id else 'unknown'}...)")
                        
                        # Process command
                        response = await self.process_command(command)
                        
                        # Add client_id back for routing
                        response["_client_id"] = client_id
                        
                        # Send response back to relay
                        await self.websocket.send(json.dumps(response))
                        
                        status = "✅" if response.get("success") else "❌"
                        print(f"{status} Response sent for: {action}")
                        
                    except json.JSONDecodeError:
                        print("❌ Received invalid JSON")
                    except Exception as e:
                        print(f"❌ Error processing command: {e}")
            
            except websockets.exceptions.ConnectionClosed:
                print("\n⚠️  Connection to relay closed. Reconnecting...")
                await asyncio.sleep(1)
            except KeyboardInterrupt:
                print("\n\n👋 Shutting down...")
                break
            except Exception as e:
                print(f"\n❌ Unexpected error: {e}")
                print("Reconnecting in 5 seconds...")
                await asyncio.sleep(5)
            finally:
                if self.websocket:
                    try:
                        await self.websocket.close()
                    except:
                        pass
                    self.websocket = None
        
        # Final cleanup
        if self.connected_to_jd:
            try:
                await self.jd_controller.disconnect()
            except:
                pass
                    await self.websocket.send(json.dumps(response))
                    
                    status = "✅" if response.get("success") else "❌"
                    print(f"{status} Response sent for: {action}")
                    
                except json.JSONDecodeError:
                    print("❌ Received invalid JSON")
                except Exception as e:
                    print(f"❌ Error processing command: {e}")
        
        except websockets.exceptions.ConnectionClosed:
            print("\n⚠️  Connection to relay closed")
        except KeyboardInterrupt:
            print("\n\n👋 Shutting down...")
        finally:
            if self.websocket:
                await self.websocket.close()
            if self.connected_to_jd:
                await self.jd_controller.disconnect()


async def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Local JDownloader Controller Client")
    parser.add_argument("--relay", default="ws://localhost:8080", help="Relay server URL")
    parser.add_argument("--controller-id", required=True, help="Unique controller ID")
    parser.add_argument("--name", help="Display name for this controller")
    
    args = parser.parse_args()
    
    client = LocalControllerClient(
        relay_url=args.relay,
        controller_id=args.controller_id,
        name=args.name
    )
    
    await client.run()


if __name__ == "__main__":
    asyncio.run(main())

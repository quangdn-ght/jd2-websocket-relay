Further Considerations
Deployment packaging - Create Docker Compose setup with relay + monitoring? Or provide Dockerfile for easy cloud deployment?

Multi-user authentication - Implement user accounts with JWT tokens? Or keep simple with controller-based API keys?

SSL/TLS support - Add WSS (WebSocket Secure) configuration? Recommend nginx reverse proxy or handle in relay server directly?

Monitoring dashboard - Build admin interface at /admin to view active controllers and clients? Include metrics like connection count, message throughput?

Message persistence - Queue commands when controller offline? Or implement simple retry logic in web client?
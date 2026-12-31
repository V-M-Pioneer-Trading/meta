# Ten services, because the split is the exercise

The system is split into ten services (eight backends, the dashboard and the MCP server) because working through real service boundaries is the point of the project, not because one ship at two requests per second needs it. The accepted cost is that a change touching routing and dispatch touches two repos, and local development needs `docker compose`, which builds each backend from its sibling repo (`docker-compose.yml:6,51,84,106,130,206,247,287`).

Source: docs/architecture.md#Why there are ten services

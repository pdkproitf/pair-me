# Codebase mining signals

Read at Step 2b of `SKILL.md` on every run, before mining the codebase.

| Signal | Primary Tool | Query | Fallback |
|---|---|---|---|
| **Layers + File Index** | `codebase-memory-mcp` `get_architecture()` | Returns layer structure directly | `ls` top-level dirs under source root |
| **Tech stack + entry points** | Manual inspection | `build.gradle`/`pom.xml`/`package.json`, run scripts | grep for common patterns |
| **Domain models** | `graphify` god nodes | Query for entity/model nodes + relationships | grep `entity/**`, `app/models/**` + inspect source |
| **Data flow** | `codebase-memory-mcp` `trace_path(mode=data_flow)` | Trace 2–3 representative chains | Manual call-chain following via `analyze-code` |
| **Endpoints** | `codebase-memory-mcp` `search_graph()` | Find all @GetMapping/@PostMapping/routes | grep `@GetMapping`/`routes.rb`/`server/api/**` |
| **Outbound deps** | `codebase-memory-mcp` `search_graph()` | Find *Client/*Service classes + HTTP calls | grep `*Client`, `*Service`, `WebClient` |
| **Events** | `codebase-memory-mcp` `search_code()` | Search for @RabbitListener/@KafkaListener | grep listeners + `application.yml`/`application.properties` |
| **Business workflows** | `graphify` community detection | Clusters of related entities/endpoints | Read integration tests + `README.md` + docs |
| **Purpose + concepts** | `graphify` semantic relationships | Query entity glossary + domain clusters | Read `README.md`, `docs/`, comments |
| **Patterns in use** | `design-patterns` (`identify` mode) | Pass the facts already mined above — layers, domain models, class names, file index | Same skill, reading the file index manually |

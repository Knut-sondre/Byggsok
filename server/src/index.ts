#!/usr/bin/env node

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { createServer } from "node:http";
import { randomUUID } from "node:crypto";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { loadAllDocuments } from "./data/loader.js";
import { registerTools } from "./tools/register.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const DATA_DIR = process.env.BYGGSOK_DATA_DIR || resolve(__dirname, "../../data");
const PORT = parseInt(process.env.PORT || "3000", 10);

// Load all documents at startup
console.error(`Laster referansedata fra ${DATA_DIR}...`);
const documents = loadAllDocuments(DATA_DIR);
console.error(`Klar. ${documents.length} dokumenter tilgjengelig.`);

const SERVER_INFO = {
  name: "byggsok-rettskilder",
  version: "0.1.0",
};

const SERVER_OPTIONS = {
  instructions: `Byggsok er en rettskildeserver for norsk bygningsrett. Bruk verktøyene
til å søke i plan- og bygningsloven, TEK17, SAK10, tolkningsuttalelser og
andre rettskilder. Verktøyene er nyttige når brukere stiller spørsmål om
byggesak, tekniske krav, dispensasjon, søknadsplikt, brannkrav, eller
andre emner innen norsk bygningsrett.

Tips for bruk:
- Bruk search_rettskilder for generelle søk på tvers av alle kilder
- Bruk get_lovtekst for å hente komplett tekst for en spesifikk bestemmelse
- Bruk search_tolkningsuttalelser spesifikt for departementets tolkninger
- Kombiner flere verktøykall for å gi grundige, kildebaserte svar`,
};

function createMcpServer(): McpServer {
  const server = new McpServer(SERVER_INFO, SERVER_OPTIONS);
  registerTools(server, documents);
  return server;
}

// --- Stdio mode ---
async function startStdio() {
  const server = createMcpServer();
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Byggsok MCP-server kjører (stdio-modus)");
}

// --- HTTP mode (Streamable HTTP) ---
async function startHttp() {
  const sessions = new Map<string, StreamableHTTPServerTransport>();

  const httpServer = createServer(async (req, res) => {
    const url = new URL(req.url || "/", `http://localhost:${PORT}`);

    // Health check
    if (url.pathname === "/health") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({
        status: "ok",
        documents: documents.length,
        version: SERVER_INFO.version,
      }));
      return;
    }

    // MCP endpoint
    if (url.pathname === "/mcp") {
      const sessionId = req.headers["mcp-session-id"] as string | undefined;

      if (sessionId && sessions.has(sessionId)) {
        const transport = sessions.get(sessionId)!;
        await transport.handleRequest(req, res);
        return;
      }

      if (sessionId && !sessions.has(sessionId)) {
        res.writeHead(404, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ error: "Session not found" }));
        return;
      }

      // New session
      const transport = new StreamableHTTPServerTransport({
        sessionIdGenerator: () => randomUUID(),
      });

      transport.onclose = () => {
        const sid = transport.sessionId;
        if (sid) {
          sessions.delete(sid);
          console.error(`Sesjon avsluttet: ${sid}`);
        }
      };

      const server = createMcpServer();
      await server.connect(transport);

      if (transport.sessionId) {
        sessions.set(transport.sessionId, transport);
        console.error(`Ny sesjon: ${transport.sessionId}`);
      }

      await transport.handleRequest(req, res);
      return;
    }

    res.writeHead(404, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ error: "Not found" }));
  });

  httpServer.listen(PORT, () => {
    console.error(`Byggsok MCP-server kjører på http://localhost:${PORT}/mcp`);
    console.error(`Helsesjekk: http://localhost:${PORT}/health`);
  });
}

// --- Main ---
async function main() {
  const args = process.argv.slice(2);
  const useStdio = args.includes("--stdio") || process.env.MCP_TRANSPORT === "stdio";

  if (useStdio) {
    await startStdio();
  } else {
    await startHttp();
  }
}

main().catch((err) => {
  console.error("Feil ved oppstart:", err);
  process.exit(1);
});

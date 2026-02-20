#!/usr/bin/env node

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { loadAllDocuments } from "./data/loader.js";
import {
  searchDocuments,
  findById,
  extractSection,
} from "./search/text-search.js";
import type {
  ReferenceDocument,
  RettskildeType,
  SearchResult,
} from "./search/types.js";

// Resolve data directory relative to this file
const __dirname = dirname(fileURLToPath(import.meta.url));
const DATA_DIR = resolve(__dirname, "../../data");

// Load all documents at startup
console.error(`Laster referansedata fra ${DATA_DIR}...`);
const documents = loadAllDocuments(DATA_DIR);
console.error(`Klar. ${documents.length} dokumenter tilgjengelig.`);

// Format a search result for display
function formatSearchResult(result: SearchResult): string {
  const meta = result.document.metadata;
  const doc = result.document;
  const lines: string[] = [];

  lines.push(`## ${meta.short_title} — ${meta.title}`);
  lines.push(`**Type**: ${meta.type} | **Status**: ${meta.status} | **Relevans**: ${result.score}`);
  lines.push(`**ID**: ${meta.id}`);

  if (meta.summary) {
    lines.push(`\n${meta.summary}`);
  }

  if (result.matchingExcerpts.length > 0) {
    lines.push(`\n### Relevante utdrag`);
    for (const excerpt of result.matchingExcerpts) {
      lines.push(`\n> ${excerpt.replace(/\n/g, "\n> ")}`);
    }
  }

  if (meta.source_url) {
    lines.push(`\n**Kilde**: [${meta.source_name}](${meta.source_url})`);
  }

  return lines.join("\n");
}

// Format a full document for display
function formatDocument(doc: ReferenceDocument): string {
  const meta = doc.metadata;
  const lines: string[] = [];

  lines.push(`# ${meta.short_title} — ${meta.title}`);
  lines.push(`**Type**: ${meta.type} | **Status**: ${meta.status}`);
  lines.push(`**Kilde**: ${meta.source_name}${meta.source_url ? ` (${meta.source_url})` : ""}`);
  lines.push(`**Sist verifisert**: ${meta.last_verified || "ukjent"}`);

  if (meta.related && meta.related.length > 0) {
    lines.push(`**Relaterte**: ${meta.related.join(", ")}`);
  }

  lines.push(`\n---\n`);
  lines.push(doc.content);

  return lines.join("\n");
}

// Create MCP server
const server = new McpServer(
  {
    name: "byggsok-rettskilder",
    version: "0.1.0",
  },
  {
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
  }
);

// Tool: search_rettskilder
server.tool(
  "search_rettskilder",
  "Søk i alle rettskilder for norsk bygningsrett. Returnerer relevante dokumenter sortert etter relevans.",
  {
    query: z.string().optional().describe("Fritekst-søk, f.eks. 'dispensasjon plankrav'"),
    type: z
      .enum([
        "lov",
        "forskrift",
        "veiledning",
        "tolkningsuttalelse",
        "forarbeid",
        "rundskriv",
        "temaveileder",
      ])
      .optional()
      .describe("Filtrer på rettskildetype"),
    paragraf: z
      .string()
      .optional()
      .describe("Filtrer på lovparagraf, f.eks. 'pbl-19-2' eller '19-2'"),
    topic: z
      .string()
      .optional()
      .describe("Filtrer på emneord, f.eks. 'dispensasjon' eller 'brann'"),
    max_results: z
      .number()
      .optional()
      .default(5)
      .describe("Maks antall resultater (standard: 5)"),
  },
  async ({ query, type, paragraf, topic, max_results }) => {
    const results = searchDocuments(documents, {
      query: query || undefined,
      type: type as RettskildeType | undefined,
      paragraf: paragraf || undefined,
      topic: topic || undefined,
      maxResults: max_results,
    });

    if (results.length === 0) {
      return {
        content: [
          {
            type: "text" as const,
            text: "Ingen treff. Prøv å justere søket — bruk bredere termer eller fjern filtre.",
          },
        ],
      };
    }

    const formatted = results.map(formatSearchResult).join("\n\n---\n\n");
    const header = `Fant ${results.length} relevante rettskilder:\n\n`;

    return {
      content: [{ type: "text" as const, text: header + formatted }],
    };
  }
);

// Tool: get_lovtekst
server.tool(
  "get_lovtekst",
  "Hent komplett lovtekst/forskriftstekst for en spesifikk bestemmelse med alle merknader.",
  {
    id: z
      .string()
      .describe(
        "Dokument-ID, f.eks. 'pbl-kap19', 'tek17-kap11', 'sak10-kap2-4'"
      ),
    section: z
      .string()
      .optional()
      .describe(
        "Hent bare en spesifikk seksjon, f.eks. '§ 19-2' eller 'Vilkår for dispensasjon'"
      ),
  },
  async ({ id, section }) => {
    const doc = findById(documents, id);

    if (!doc) {
      // Prøv å søke etter ID som delstreng
      const matches = documents.filter(
        (d) =>
          d.metadata.id.includes(id) ||
          (d.metadata.law_reference && d.metadata.law_reference.includes(id))
      );

      if (matches.length === 1) {
        const match = matches[0];
        const text = section
          ? extractSection(match.content, section) || match.content
          : formatDocument(match);

        return { content: [{ type: "text" as const, text }] };
      }

      if (matches.length > 1) {
        const suggestions = matches
          .map((m) => `- ${m.metadata.id}: ${m.metadata.short_title} — ${m.metadata.title}`)
          .join("\n");
        return {
          content: [
            {
              type: "text" as const,
              text: `Fant flere mulige treff for '${id}':\n\n${suggestions}\n\nBruk den fulle ID-en for å hente riktig dokument.`,
            },
          ],
        };
      }

      return {
        content: [
          {
            type: "text" as const,
            text: `Fant ikke dokument med ID '${id}'. Bruk list_sources for å se tilgjengelige dokumenter.`,
          },
        ],
      };
    }

    if (section) {
      const extracted = extractSection(doc.content, section);
      if (extracted) {
        return {
          content: [
            {
              type: "text" as const,
              text: `# ${doc.metadata.short_title} — ${section}\n\n${extracted}`,
            },
          ],
        };
      }
      return {
        content: [
          {
            type: "text" as const,
            text: `Fant ikke seksjon '${section}' i ${doc.metadata.short_title}. Returnerer hele dokumentet.\n\n${formatDocument(doc)}`,
          },
        ],
      };
    }

    return {
      content: [{ type: "text" as const, text: formatDocument(doc) }],
    };
  }
);

// Tool: search_tolkningsuttalelser
server.tool(
  "search_tolkningsuttalelser",
  "Søk spesifikt i tolkningsuttalelser fra KDD og DIBK om plan- og bygningsloven.",
  {
    paragraf: z
      .string()
      .optional()
      .describe("Lovparagraf det uttales om, f.eks. 'pbl-19-2'"),
    tema: z
      .string()
      .optional()
      .describe("Tema/emneord, f.eks. 'dispensasjon', 'plankrav'"),
    fritekst: z
      .string()
      .optional()
      .describe("Fritekst-søk i uttalelsenes innhold"),
  },
  async ({ paragraf, tema, fritekst }) => {
    const results = searchDocuments(documents, {
      query: fritekst || tema || undefined,
      type: "tolkningsuttalelse",
      paragraf: paragraf || undefined,
      topic: tema || undefined,
      maxResults: 10,
    });

    if (results.length === 0) {
      return {
        content: [
          {
            type: "text" as const,
            text: "Ingen tolkningsuttalelser funnet for dette søket. Prøv bredere søketermer.",
          },
        ],
      };
    }

    const formatted = results
      .map((r) => {
        const meta = r.document.metadata;
        const lines: string[] = [];
        lines.push(`## ${meta.short_title}`);
        lines.push(`**${meta.title}**`);

        if ("question_summary" in meta && meta.question_summary) {
          lines.push(`\n**Spørsmål**: ${meta.question_summary}`);
        }
        if ("conclusion_summary" in meta && meta.conclusion_summary) {
          lines.push(`**Konklusjon**: ${meta.conclusion_summary}`);
        }
        if ("law_sections" in meta && meta.law_sections) {
          lines.push(
            `**Berørte bestemmelser**: ${(meta.law_sections as string[]).join(", ")}`
          );
        }
        if (meta.source_url) {
          lines.push(`**Kilde**: [${meta.source_name}](${meta.source_url})`);
        }

        return lines.join("\n");
      })
      .join("\n\n---\n\n");

    return {
      content: [
        {
          type: "text" as const,
          text: `Fant ${results.length} tolkningsuttalelse(r):\n\n${formatted}`,
        },
      ],
    };
  }
);

// Tool: list_sources
server.tool(
  "list_sources",
  "List alle tilgjengelige rettskilder, eventuelt filtrert på type.",
  {
    type: z
      .enum([
        "lov",
        "forskrift",
        "veiledning",
        "tolkningsuttalelse",
        "forarbeid",
        "rundskriv",
        "temaveileder",
      ])
      .optional()
      .describe("Filtrer på rettskildetype"),
  },
  async ({ type }) => {
    let filtered = documents;
    if (type) {
      filtered = filtered.filter((d) => d.metadata.type === type);
    }

    if (filtered.length === 0) {
      return {
        content: [
          {
            type: "text" as const,
            text: type
              ? `Ingen rettskilder av typen '${type}' er tilgjengelige ennå.`
              : "Ingen rettskilder er lastet.",
          },
        ],
      };
    }

    // Grupper etter type
    const grouped = new Map<string, ReferenceDocument[]>();
    for (const doc of filtered) {
      const key = doc.metadata.type;
      if (!grouped.has(key)) grouped.set(key, []);
      grouped.get(key)!.push(doc);
    }

    const lines: string[] = [
      `# Tilgjengelige rettskilder (${filtered.length} dokumenter)\n`,
    ];

    for (const [typeName, docs] of grouped) {
      lines.push(`## ${typeName} (${docs.length})`);
      for (const doc of docs) {
        lines.push(
          `- **${doc.metadata.id}**: ${doc.metadata.short_title} — ${doc.metadata.title}`
        );
      }
      lines.push("");
    }

    return {
      content: [{ type: "text" as const, text: lines.join("\n") }],
    };
  }
);

// Start the server
async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Byggsok MCP-server kjører (stdio-modus)");
}

main().catch((err) => {
  console.error("Feil ved oppstart:", err);
  process.exit(1);
});

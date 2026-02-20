import type {
  ReferenceDocument,
  SearchResult,
  RettskildeType,
} from "./types.js";

/**
 * Normaliserer tekst for søk: lowercase, fjerner diakritiske tegn.
 */
function normalize(text: string): string {
  return text.toLowerCase().replace(/[æ]/g, "ae").replace(/[ø]/g, "oe").replace(/[å]/g, "aa");
}

/**
 * Deler en søkestreng i individuelle termer.
 */
function tokenize(query: string): string[] {
  return normalize(query)
    .split(/\s+/)
    .filter((t) => t.length > 1);
}

/**
 * Henter relevante utdrag fra innholdet som matcher søketermene.
 */
function extractExcerpts(
  content: string,
  terms: string[],
  maxExcerpts: number = 3,
  contextChars: number = 200
): string[] {
  const excerpts: string[] = [];
  const normalizedContent = normalize(content);

  for (const term of terms) {
    let startPos = 0;
    while (excerpts.length < maxExcerpts) {
      const idx = normalizedContent.indexOf(term, startPos);
      if (idx === -1) break;

      const excerptStart = Math.max(0, idx - contextChars / 2);
      const excerptEnd = Math.min(
        content.length,
        idx + term.length + contextChars / 2
      );

      let excerpt = content.slice(excerptStart, excerptEnd).trim();
      if (excerptStart > 0) excerpt = "..." + excerpt;
      if (excerptEnd < content.length) excerpt = excerpt + "...";

      // Unngå dupliserte utdrag som overlapper
      const isDuplicate = excerpts.some(
        (e) => e.includes(excerpt.slice(10, 50)) || excerpt.includes(e.slice(10, 50))
      );
      if (!isDuplicate) {
        excerpts.push(excerpt);
      }

      startPos = idx + term.length;
    }
  }

  return excerpts;
}

/**
 * Beregner en relevans-score for et dokument gitt søketermer.
 *
 * Vekting:
 * - Treff i id: 10 poeng
 * - Treff i title/short_title: 8 poeng
 * - Treff i summary: 6 poeng
 * - Treff i topics: 5 poeng per topic
 * - Treff i content: 1 poeng per forekomst (maks 10)
 */
function scoreDocument(
  doc: ReferenceDocument,
  terms: string[]
): number {
  let score = 0;
  const meta = doc.metadata;

  const normalizedId = normalize(meta.id);
  const normalizedTitle = normalize(meta.title);
  const normalizedShortTitle = normalize(meta.short_title);
  const normalizedSummary = normalize(meta.summary || "");
  const normalizedTopics = meta.topics.map(normalize);
  const normalizedContent = normalize(doc.content);

  for (const term of terms) {
    // ID-match (eksakt eller delvis)
    if (normalizedId.includes(term)) score += 10;

    // Tittel-match
    if (normalizedTitle.includes(term)) score += 8;
    if (normalizedShortTitle.includes(term)) score += 8;

    // Sammendrag-match
    if (normalizedSummary.includes(term)) score += 6;

    // Topic-match
    for (const topic of normalizedTopics) {
      if (topic.includes(term) || term.includes(topic)) score += 5;
    }

    // Innholds-match (tell forekomster, maks 10 poeng)
    let contentHits = 0;
    let pos = 0;
    while (pos < normalizedContent.length && contentHits < 10) {
      const idx = normalizedContent.indexOf(term, pos);
      if (idx === -1) break;
      contentHits++;
      pos = idx + term.length;
    }
    score += contentHits;
  }

  return score;
}

/**
 * Søker i alle dokumenter med fritekst og valgfrie filtre.
 */
export function searchDocuments(
  documents: ReferenceDocument[],
  options: {
    query?: string;
    type?: RettskildeType;
    paragraf?: string;
    topic?: string;
    maxResults?: number;
  }
): SearchResult[] {
  const { query, type, paragraf, topic, maxResults = 10 } = options;

  // Filtrer på type
  let filtered = documents;
  if (type) {
    filtered = filtered.filter((d) => d.metadata.type === type);
  }

  // Filtrer på paragraf (sjekk id, law_reference, chapter+section, law_sections)
  if (paragraf) {
    const normalizedParagraf = normalize(paragraf);
    filtered = filtered.filter((d) => {
      const meta = d.metadata;
      if (normalize(meta.id).includes(normalizedParagraf)) return true;
      if (meta.law_reference && normalize(meta.law_reference).includes(normalizedParagraf))
        return true;
      if (
        meta.type === "tolkningsuttalelse" &&
        "law_sections" in meta &&
        (meta as any).law_sections?.some((s: string) =>
          normalize(s).includes(normalizedParagraf)
        )
      )
        return true;
      return false;
    });
  }

  // Filtrer på topic
  if (topic) {
    const normalizedTopic = normalize(topic);
    filtered = filtered.filter((d) =>
      d.metadata.topics.some(
        (t) =>
          normalize(t).includes(normalizedTopic) ||
          normalizedTopic.includes(normalize(t))
      )
    );
  }

  // Hvis ingen fritekst-query, returner alle filtrerte med score 1
  if (!query) {
    return filtered.slice(0, maxResults).map((doc) => ({
      document: doc,
      score: 1,
      matchingExcerpts: [],
    }));
  }

  // Score og sorter
  const terms = tokenize(query);
  if (terms.length === 0) {
    return filtered.slice(0, maxResults).map((doc) => ({
      document: doc,
      score: 1,
      matchingExcerpts: [],
    }));
  }

  const scored: SearchResult[] = filtered
    .map((doc) => ({
      document: doc,
      score: scoreDocument(doc, terms),
      matchingExcerpts: extractExcerpts(doc.content, terms),
    }))
    .filter((r) => r.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, maxResults);

  return scored;
}

/**
 * Finner et dokument basert på eksakt ID.
 */
export function findById(
  documents: ReferenceDocument[],
  id: string
): ReferenceDocument | undefined {
  return documents.find((d) => d.metadata.id === id);
}

/**
 * Henter en spesifikk seksjon fra et dokuments innhold basert på overskrift.
 */
export function extractSection(
  content: string,
  sectionHeading: string
): string | null {
  const lines = content.split("\n");
  const normalizedTarget = normalize(sectionHeading);

  let capturing = false;
  let capturedLevel = 0;
  const captured: string[] = [];

  for (const line of lines) {
    const headingMatch = line.match(/^(#{1,4})\s+(.+)$/);

    if (headingMatch) {
      const level = headingMatch[1].length;
      const heading = headingMatch[2];

      if (capturing && level <= capturedLevel) {
        break; // Neste seksjon på samme eller høyere nivå
      }

      if (normalize(heading).includes(normalizedTarget)) {
        capturing = true;
        capturedLevel = level;
      }
    }

    if (capturing) {
      captured.push(line);
    }
  }

  return captured.length > 0 ? captured.join("\n").trim() : null;
}

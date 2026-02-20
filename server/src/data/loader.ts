import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import matter from "gray-matter";
import type { ReferenceDocument, Frontmatter } from "../search/types.js";

/**
 * Rekursivt finner alle .md-filer i en mappe (ekskluderer README.md).
 */
function findMarkdownFiles(dir: string): string[] {
  const results: string[] = [];

  for (const entry of readdirSync(dir)) {
    const fullPath = join(dir, entry);
    const stat = statSync(fullPath);

    if (stat.isDirectory()) {
      results.push(...findMarkdownFiles(fullPath));
    } else if (
      entry.endsWith(".md") &&
      entry !== "README.md" &&
      !entry.startsWith("_")
    ) {
      results.push(fullPath);
    }
  }

  return results;
}

/**
 * Parser en enkelt markdown-fil med frontmatter.
 */
function parseDocument(
  filePath: string,
  dataDir: string
): ReferenceDocument | null {
  try {
    const raw = readFileSync(filePath, "utf-8");
    const { data, content } = matter(raw);

    // Valider at nødvendige felter finnes
    if (!data.id || !data.type || !data.title) {
      console.warn(
        `Hopper over ${filePath}: mangler nødvendige frontmatter-felter (id, type, title)`
      );
      return null;
    }

    return {
      metadata: data as Frontmatter,
      content: content.trim(),
      filePath: relative(dataDir, filePath),
    };
  } catch (err) {
    console.error(`Feil ved parsing av ${filePath}:`, err);
    return null;
  }
}

/**
 * Laster alle referansedokumenter fra data-mappen.
 */
export function loadAllDocuments(dataDir: string): ReferenceDocument[] {
  const files = findMarkdownFiles(dataDir);
  const documents: ReferenceDocument[] = [];

  for (const file of files) {
    const doc = parseDocument(file, dataDir);
    if (doc) {
      documents.push(doc);
    }
  }

  console.error(
    `Lastet ${documents.length} referansedokumenter fra ${dataDir}`
  );
  return documents;
}

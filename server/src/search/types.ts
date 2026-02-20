/** Rettskildetyper som samsvarer med schema */
export type RettskildeType =
  | "lov"
  | "forskrift"
  | "veiledning"
  | "tolkningsuttalelse"
  | "forarbeid"
  | "rundskriv"
  | "temaveileder";

export type RettskildeStatus = "gjeldende" | "historisk" | "opphevet";

/** Felles frontmatter-felter for alle rettskilder */
export interface BaseFrontmatter {
  id: string;
  type: RettskildeType;
  title: string;
  short_title: string;
  summary: string;
  law_reference?: string;
  chapter?: string;
  section?: string;
  topics: string[];
  source_url?: string;
  source_name: string;
  date: string;
  last_verified?: string;
  status: RettskildeStatus;
  related?: string[];
}

/** Ekstra felter for lov/forskrift */
export interface LovFrontmatter extends BaseFrontmatter {
  type: "lov" | "forskrift";
  effective_date?: string;
  amendment_history?: string;
}

/** Ekstra felter for tolkningsuttalelser */
export interface TolkningsuttalelseFrontmatter extends BaseFrontmatter {
  type: "tolkningsuttalelse";
  issuer: string;
  case_reference?: string;
  question_summary?: string;
  conclusion_summary?: string;
  law_sections: string[];
}

/** Ekstra felter for veiledning */
export interface VeiledningFrontmatter extends BaseFrontmatter {
  type: "veiledning";
  regulation_reference: string;
}

/** Ekstra felter for forarbeid */
export interface ForarbeidFrontmatter extends BaseFrontmatter {
  type: "forarbeid";
  document_type: "ot-prp" | "prop-l" | "nou" | "innst-o" | "innst-l";
  parliament_session?: string;
}

/** Union av alle frontmatter-typer */
export type Frontmatter =
  | LovFrontmatter
  | TolkningsuttalelseFrontmatter
  | VeiledningFrontmatter
  | ForarbeidFrontmatter
  | BaseFrontmatter;

/** Et lastet referansedokument */
export interface ReferenceDocument {
  /** Frontmatter-metadata */
  metadata: Frontmatter;
  /** Markdown-innholdet (uten frontmatter) */
  content: string;
  /** Relativ filsti fra data-mappen */
  filePath: string;
}

/** Søkeresultat med relevans-score */
export interface SearchResult {
  document: ReferenceDocument;
  score: number;
  /** Utdrag fra innholdet som matchet søket */
  matchingExcerpts: string[];
}

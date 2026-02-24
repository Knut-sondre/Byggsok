# Visuell kunnskapsgraf — Byggsok

> Oppgave: Bygg en interaktiv visuell kunnskapsgraf av hypergraph.json
> Branch: `claude/visual-knowledge-graph-4Vejd`
> Dato: 2026-02-24

## Arkitektur

### Teknologivalg
- **Sigma.js v3** — WebGL-basert grafrendering (høy ytelse for 1400+ noder)
- **graphology** — In-memory grafstruktur
- **ForceAtlas2** — Force-directed layout (web worker)
- **Vanilla JS** — Ingen byggeverktøy nødvendig, CDN-laster biblioteker

### Datakonvertering: Hypergraf → Graf
Hypergrafen har N:M-relasjoner (én hyperkant → flere seksjoner/temaer/begreper).
Sigma.js støtter kun parvise kanter, så vi dekomponerer:

```
Hyperkant he:123 {document: "dok:X", sections: [A, B], themes: [T], concepts: [C]}
  → Kant: dok:X → A (type: tolker)
  → Kant: dok:X → B (type: utfyller)
  → Kant: dok:X → T (type: tema)
  → Kant: dok:X → C (type: begrep)
```

### Nodestrategi
| Nodetype | Farge | Størrelse | Posisjon |
|----------|-------|-----------|----------|
| law_section (PBL) | Blå (#3b82f6) | 6 | Klynge venstre |
| law_section (SAK10) | Grønn (#10b981) | 6 | Klynge topp-høyre |
| law_section (TEK17) | Oransje (#f59e0b) | 6 | Klynge bunn-høyre |
| document | Lilla (#8b5cf6) | 3 | Nær tilknyttede seksjoner |
| chapter | Indigo (#6366f1) | 10 | Sentrum av sine seksjoner |
| theme | Rosa (#ec4899) | 8 | Distribuert |
| concept | Teal (#14b8a6) | 5 | Distribuert |
| court_ruling | Rød (#ef4444) | 5 | Nær tilknyttede seksjoner |
| circular | Amber (#d97706) | 5 | Nær tilknyttede seksjoner |

### Interaktivitet
- [ ] Klikk node → vis detaljer i sidepanel
- [ ] Hover → highlight naboer, dim resten
- [ ] Søkefelt → finn paragrafer, dokumenter, temaer
- [ ] Filter per lov (PBL/SAK10/TEK17)
- [ ] Filter per nodetype
- [ ] Filter per relasjonstype
- [ ] Zoom/pan

## Implementeringsplan

- [x] Planlegg arkitektur
- [ ] Bygg HTML/CSS-skjelett med kontrollpanel
- [ ] Last Sigma.js + graphology fra CDN
- [ ] Konverter hypergraph.json → graphology-graf
- [ ] Implementer ForceAtlas2 layout
- [ ] Legg til node hover/klikk-interaksjon
- [ ] Legg til sidepanel med nodedetaljer
- [ ] Legg til søk og filtrering
- [ ] Test med fullstendig datasett
- [ ] Commit og push

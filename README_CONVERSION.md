# PBL to KDD Conversion - Quick Start Guide

## Hva er dette?

Dette scriptet konverterer alle 300 PBL-filer fra `tolkningsuttalelser/pbl/` til det strukturerte KDD-formatet med YAML frontmatter og Claude-genererte oppsummeringer.

## Quick Start (5 minutter)

### 1. Install dependencies
```bash
pip install anthropic pyyaml
```

### 2. Set API key
```bash
export ANTHROPIC_API_KEY='sk-ant-...'
```

### 3. Test with 10 files
```bash
cd /home/user/Byggsok
python3 convert_pbl_to_kdd.py --limit 10
```

This will take 2-3 minutes and show progress like:
```
[1/10] Converting 08_2303-11.md -> ulovlighetsoppfoelging/...
         ✓ Converted successfully
[2/10] Converting 10_2102-3.md -> avstand-spesialtiltak/...
         ✓ Converted successfully
```

### 4. Check output
```bash
ls -la data/tolkningsuttalelser/kdd/avstand-spesialtiltak/
cat data/tolkningsuttalelser/kdd/avstand-spesialtiltak/2010-10_2102-3.md | head -30
```

### 5. Run full conversion (all 300 files)
```bash
python3 convert_pbl_to_kdd.py
```

This will take 60-90 minutes.

## Output Structure

Files are organized by theme:
```
data/tolkningsuttalelser/kdd/
├── avstand-hovedregel/
├── avstand-spesialtiltak/
├── saksbehandling/
├── soknadsplikt/
└── ... (22 more themes)
```

Each file contains:
- YAML frontmatter with metadata
- Original body text

Example filename: `2010-10_2102-3.md`

## File Format

```yaml
---
id: kdd-2010-10_2102-3
type: tolkningsuttalelse
title: § 31-2 - Om tiltak på eksisterende bebyggelse
short_title: Om tiltak på eksisterende bebyggelse
summary: >
  [Claude-generated 1-3 sentences, max 500 chars]
topics:
- avstand-spesialtiltak
source_url: https://www.regjeringen.no/...
source_name: KDD
date: 2010
last_verified: "2026-02-23"
status: gjeldende
issuer: KDD
case_reference: 10/2102-3
question_summary: >
  [Claude-generated question, max 200 chars]
conclusion_summary: >
  [Claude-generated conclusion, max 200 chars]
law_sections: []
related: []
---

[Original markdown body continues here...]
```

## Features

- **Automatic theme mapping**: Uses THEME_MAP from generate_index.py (370 entries)
- **Smart extraction**: Pulls title, source, reference from each file
- **Claude API integration**: Generates 3 types of summaries
- **Error handling**: Automatic retries with exponential backoff
- **Progress reporting**: Shows [X/Y] status for each file
- **Theme summary**: Breaks down conversions by theme

## What Gets Generated

For each of the 300 PBL files:

1. **Metadata extraction** (automatic)
   - Title from `# §...`
   - Source URL from `**Kilde:**`
   - Reference from `**Referanse:**`

2. **Claude API call**
   - Sends title + full body text
   - Gets back: summary, question_summary, conclusion_summary

3. **File creation**
   - Creates YAML frontmatter
   - Preserves original body text
   - Saves to `data/tolkningsuttalelser/kdd/{theme}/{year}-{reference}.md`

## Theme Distribution

The 300 files are distributed across 26 themes:

| Theme | Files |
|-------|-------|
| saksbehandling | 40 |
| soknadsplikt | 32 |
| infrastruktur-tilknytning | 28 |
| ulovlighetsoppfoelging | 21 |
| avstand-hovedregel | 17 |
| bruksendring | 16 |
| avstand-spesialtiltak | 13 |
| bortfall-av-tillatelse | 13 |
| frittliggende-smaabygg | 13 |
| ... | ... |

## Timing

- **10 files**: 2-3 minutes
- **50 files**: 10-15 minutes
- **100 files**: 20-30 minutes
- **300 files**: 60-90 minutes

## Troubleshooting

### "ANTHROPIC_API_KEY environment variable not set!"
Set it:
```bash
export ANTHROPIC_API_KEY='sk-ant-...'
```

### Script doesn't find files
Make sure you're in the right directory:
```bash
cd /home/user/Byggsok
```

### Files not being created
Check the output directory exists:
```bash
mkdir -p data/tolkningsuttalelser/kdd/
```

### API errors
The script has built-in retry logic. If you hit rate limits, just run again.

## Documentation

For detailed documentation, see:
- `CONVERSION_GUIDE.md` - Full user guide
- This file - Quick start

## Next Steps After Conversion

1. Verify output:
   ```bash
   ls -la data/tolkningsuttalelser/kdd/*/
   ```

2. Sample check:
   ```bash
   head -40 data/tolkningsuttalelser/kdd/avstand-spesialtiltak/2010-10_2102-3.md
   ```

3. Count converted files:
   ```bash
   find data/tolkningsuttalelser/kdd -name "*.md" | wc -l
   ```

4. Commit to git:
   ```bash
   git add data/tolkningsuttalelser/kdd/
   git commit -m "Convert PBL tolkningsuttalelser to KDD format"
   ```

## Script Location

```
/home/user/Byggsok/convert_pbl_to_kdd.py
```

## Requirements

- Python 3.7+
- anthropic >= 0.7.0
- pyyaml >= 6.0
- Claude API key from Anthropic

## Support

If something goes wrong:
1. Check the error message
2. Refer to Troubleshooting section
3. See CONVERSION_GUIDE.md for more details

Good luck with the conversion!

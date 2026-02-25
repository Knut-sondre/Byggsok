# Kvalitetskontroll: PBL lovtekstfiler

**Dato:** 2026-02-25
**Omfang:** Alle 35 filer i `data/lov/pbl/`
**Metode:** Sammenligning mot offisiell lovtekst fra Lovdata (via sekundaerkilder, da Lovdata blokkerer direkte scraping)

---

## Sammendrag

**Ingen av de 35 filene kan brukes som paalitelig juridisk kilde i sin naavaerende form.**

Gjennomgangen avdekker systematiske problemer:
- **Parafrasering** fremfor ordrett lovtekst i samtlige filer
- **Utdatert lovtekst** som ikke reflekterer lovendringer etter 2014-2023
- **Fiktive paragrafer** som ikke eksisterer i loven
- **Kapittelforskyvning** der innhold er plassert under feil kapittel
- **Direkte feil rettsregler** som sier det motsatte av gjeldende lov

---

## Klassifisering per fil

### KRITISK -- Helt upaalitelig (maa skrives paa nytt)

| Fil | Hovedproblem |
|-----|-------------|
| kap01 | 6-7 av 9 paragrafer har vesentlige avvik. ss 1-3 og ss 1-5 har helt feil innhold. |
| kap05 | ss 5-7 har helt feil innhold (opphevet bestemmelse). ss 5-4 mangler 4 av 5 ledd. |
| kap08 | Utdatert -- reflekterer lovtekst foer 2017/2021-endringene. Alle 5 paragrafer avviker. |
| kap09 | Fullstendig utdatert -- kapittel 9 ble revidert i 2021. Alle paragrafer har feil. |
| kap15 | 5 fiktive paragrafer (ss 15-4 til 15-8) som ikke eksisterer i loven. |
| **kap16** | **Inneholder kap 17-innhold (utbyggingsavtaler). Kap 16 = ekspropriasjon.** |
| **kap17** | **Inneholder kap 18-innhold (opparbeidelsesplikt). Kap 17 = utbyggingsavtaler.** |
| kap20 | Mangler 4+ paragrafer. ss 20-3 markert opphevet men er gjeninnfoert. |
| **kap21** | **ss 21-9: Sier fristen "kan forlenges" -- loven sier "kan IKKE forlenges". Diametralt feil.** |
| kap22 | Alle 5 paragrafer forenklet/parafrasert. Mangler seriositetsvilkaar i ss 22-3. |
| kap23 | Feil titler, feil nummerering, innhold forskjovet mellom paragrafer. |
| kap24 | Feil i ss 24-1 foerste ledd. ss 24-2 eksisterer muligens ikke som separat paragraf. |
| kap27 | Alle paragrafer avviker. Skrivefeil i ss 27-4. ss 27-5 mangler kumulativt vilkaar. |
| kap28 | Feil i ss 28-1 andre setning. Mulig nummerforskyvning ss 28-3/28-4. |
| **kap29** | **ss 29-1 og 29-2 har byttet innhold. Mangler ss 29-7a, 29-7b, 29-8, 29-10-12.** |
| kap30 | Alle 6 paragrafer har helt feil innhold sammenlignet med gjeldende lov. |
| **kap31** | **Fundamentalt utdatert -- kap 31 ble revidert 1. jan 2023. Mangler 8 paragrafer.** |
| kap32 | ss 32-9 og ss 32-10 har feil innhold. De fleste paragrafer sterkt forenklet. |

### DELVIS PAALITELIG -- Krever revisjon men har riktig grunnstruktur

| Fil | Hovedproblem |
|-----|-------------|
| kap03 | Mangler ledd i ss 3-1, 3-3, 3-7. |
| kap06 | Noe parafrasering i ss 6-4. I hovedsak korrekt. |
| kap07 | Mangler "langsiktige utviklingsmaal" (2015-tillegg) i ss 7-1. |
| kap11 | Feil tittel/innhold i ss 11-16. Mangler ss 11-8a og ss 11-18. |
| kap12 | Mangler vindkraft-tillegg i ss 12-1. Stavefeil i ss 12-7. |
| kap14 | Feil tittel paa ss 14-4. Ellers rimelig korrekt. |
| kap18 | Riktig kapittel men feil paragrafnummerering internt. |
| kap19 | Mangler dispensasjonsforbud i ss 19-2. ss 19-3 mangler 3 setninger. |
| kap25 | Manglende ledd, forenklet struktur. |
| kap26 | Nyanseforskjeller, mulig tilfoyd innhold. |

### I HOVEDSAK PAALITELIG -- Smaa justeringer

| Fil | Merknad |
|-----|---------|
| kap02 | Ingen vesentlige avvik identifisert. |
| kap04 | Ingen vesentlige avvik identifisert. |
| kap10 | Kun ett mindre avvik i femte ledd. |
| kap13 | Smaa mulige avvik i tegnsetting. |
| kap33 | Moderat paalitelig, tematisk korrekt. |
| kap34 | Relativt paalitelig, noen ledd kan mangle i ss 34-4. |
| kap35 | Akseptabelt -- aerlig om at endringstekst ikke er gjengitt. |

---

## De mest kritiske feilene

### 1. Diametralt feil rettsregel (kap21)
**ss 21-9**: Filen sier "Fristen kan forlenges en gang med inntil 2 aar".
Loven sier **"Fristene kan ikke forlenges."**
En bruker som stoler paa filen vil tro fristforlengelse er mulig.

### 2. Kapittelforskyvning (kap15-18)
- kap15 har 5 fiktive paragrafer
- kap16 inneholder kap17-innhold (utbyggingsavtaler)
- kap17 inneholder kap18-innhold (opparbeidelsesplikt)
- kap18 har feil intern nummerering

### 3. Fundamentalt utdatert (kap31)
Kapittel 31 ble revidert 1. januar 2023. Filen mangler 8 nye paragrafer (ss 31-7 til 31-14). ss 31-1 er opphevet og har nytt innhold.

### 4. Paragrafinnhold byttet om (kap29)
ss 29-1 inneholder teksten fra ss 29-2 og omvendt.

### 5. Helt feil innhold (kap01, kap05, kap30)
- ss 1-3: Handler om Forsvaret i filen, om petroleumsroerledninger i loven
- ss 1-5: Helt annen lovtekst enn gjeldende
- ss 5-7: Beskriver opphevet bestemmelse
- Alle 6 paragrafer i kap30 har feil innhold

---

## Gjennomgaaende moenstre

1. **Parafrasering**: Ingen fil gjengir lovteksten ordrett. Teksten er konsekvent forenklet.
2. **Manglende ledd**: Typisk mangler 30-70% av leddene i hver paragraf.
3. **Utdaterte lovendringer**: Mange filer reflekterer lovtekst foer endringer i 2014, 2015, 2017, 2021 og 2023.
4. **Manglende lovhenvisninger**: Kryss-referanser til andre paragrafer er ofte utelatt.
5. **Feil paragraftitler**: Flere paragrafer har feil eller utdaterte titler.
6. **Redaksjonelt innhold blandet med lovtekst**: Grensen mellom lovtekst og merknader er uklar.

---

## Anbefalt prioritering for korrigering

### Prioritet 1 -- Akutt (direkte villedende)
1. ss 21-9 (feil rettsregel)
2. kap16/17-forskyvningen
3. kap15 fiktive paragrafer
4. kap29 ss 29-1/29-2 ombytting
5. kap31 (mangler 8 paragrafer)

### Prioritet 2 -- Hoey (vesentlig ufullstendig)
6. kap01 (6-7 paragrafer med feil)
7. kap05 (4 paragrafer med feil)
8. kap08, kap09 (fullstendig utdatert)
9. kap20, kap22, kap23 (strukturelle feil)
10. kap30, kap32 (feil innhold)

### Prioritet 3 -- Middels (delvis paalitelig)
11. kap03, kap11, kap12, kap18, kap19
12. kap25, kap27, kap28

### Prioritet 4 -- Lav (smaa justeringer)
13. kap02, kap04, kap06, kap07, kap10, kap13, kap14
14. kap26, kap33, kap34, kap35

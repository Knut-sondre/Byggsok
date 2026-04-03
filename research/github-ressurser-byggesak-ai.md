# GitHub-referanseliste for byggesak-AI

Sist oppdatert: 2026-04-03

Oversikt over GitHub-repoer og maskinlesbare ressurser som er relevante for utvikling av byggesak-AI-systemet. Organisert etter kategori med beskrivelse av hva som faktisk finnes i hvert repo.

-----

## 1. Lovdata / norsk lov som maskinlesbar data

### cloveras/lovdata2

- **URL:** https://github.com/cloveras/lovdata2
- **Sprak:** Python
- **Innhold:** Pipeline for nedlasting og konvertering av Lovdatas offisielle datasett (lover og sentrale forskrifter) til maskinlesbare formater.
- **Maskinlesbart:** XML → HTML, Markdown og JSON med renset metadata. OpenAPI 3.1-spesifikasjon for et tenkt REST-grensesnitt.
- **Skript:** `download_raw.py` (laster ned tar.bz2 fra Lovdata API), `prepare_xml.py` (parser og pretty-printer XML), `build_dataset.py` (bygger HTML/MD/JSON).
- **Relevans:** Gir pbl., SAK10, TEK17 og alle andre lover/forskrifter i maskinlesbart format. Kan brukes som datakilde for referansebiblioteket.

### Jakobkoding2/lovdata-legal-ai

- **URL:** https://github.com/Jakobkoding2/lovdata-legal-ai
- **Sprak:** Python
- **Innhold:** Autonom pipeline som henter norske lovtekster fra Lovdata API, bygger FAISS semantisk indeks med multilingual embeddings, og trener juridisk chat-modell.
- **Maskinlesbart:** Parquet-filer med prosesserte lovtekster, FAISS-indeks, JSONL for finetuning.
- **Relevans:** Arkitekturmønster for semantisk søk i pbl./TEK17/SAK10. Embedding-pipeline kan gjenbrukes.

### haakonjacobsen/LovGPT

- **URL:** https://github.com/haakonjacobsen/LovGPT
- **Sprak:** Python
- **Innhold:** RAG-basert spørring mot samlinger av norske juridiske ressurser med LangChain og GPT-4.
- **Relevans:** Referansearkitektur for juridisk RAG. Viser tilnærming til norsk juridisk AI etter at Lovdata API viste seg utilstrekkelig for direkte AI-bruk.

### HNygard/norsk-lovtidend

- **URL:** https://github.com/HNygard/norsk-lovtidend
- **Sprak:** Data + skript
- **Innhold:** Komplett kopi av alle kunngjøringer i Norsk Lovtidend (fra Lovdata.no). Offentlige dokumenter, fritt tilgjengelig.
- **Maskinlesbart:** Strukturerte kunngjøringsfiler. Online-visning pa hnygard.github.io/norsk-lovtidend/.
- **Relevans:** Sporing av lovendringer i pbl./SAK10/TEK17 over tid. NB: Kun kunngjøringer, ikke konsolidert lovtekst.
- **Juridisk merknad:** Kunngjøringene kan brukes fritt, men Lovdatas konsoliderte/ajourførte regelverk har vern etter andsverkloven.

-----

## 2. DiBK veivisere (maskinlesbar beslutningslogikk i JSON)

Alle DiBK-veiviserne bruker rammeverket **losen** og lagrer beslutningslogikk som deklarativ JSON. Hver JSON-fil definerer spørsmalstre, betingelser, valg og resultatsider.

### DirektoratetForByggkvalitet/losen

- **URL:** https://github.com/DirektoratetForByggkvalitet/losen
- **Sprak:** TypeScript/JavaScript (MIT-lisens)
- **Innhold:** Fleksibelt wizard-rammeverk som driver alle DiBK-veiviserne. Tar JSON-data inn og renderer interaktive beslutningstrær.
- **Relevans:** UI-mønster for byggesøknadsflyt. Kan gjenbrukes eller studeres for JSON-schema til beslutningslogikk.
- **Dokumentasjon:** https://dibk-storybook.firebaseapp.com/

### DirektoratetForByggkvalitet/dibk-bruksendring

- **URL:** https://github.com/DirektoratetForByggkvalitet/dibk-bruksendring
- **JSON-fil:** `src/api/bruksendring.json`
- **Innhold:** Veiviser for bruksendring. Beslutningstre som vurderer om endring er søknadspliktig.
- **Relevans:** Direkte relevant for bruksendringsreferansen (SAK10 § 3-1 bokstav c / pbl. § 20-4). Kan valideres mot egen referansefil.

### DirektoratetForByggkvalitet/dibk-bus-garasje

- **URL:** https://github.com/DirektoratetForByggkvalitet/dibk-bus-garasje
- **JSON-fil:** `src/api/bus-trappeveiviser.json`
- **Innhold:** Veiviser for «Bygg Uten a Søke» - garasje. Trinnvis vurdering av om garasje kan bygges uten søknad.
- **Relevans:** Inneholder DiBKs egen logikk for SAK10 §§ 4-1 ff. Direkte relevant for trigger-filen om unntak fra søknadsplikt.

### DirektoratetForByggkvalitet/dibk-bus-tilbygg

- **URL:** https://github.com/DirektoratetForByggkvalitet/dibk-bus-tilbygg
- **JSON-fil:** `src/api/bus-tilbygg.json`
- **Innhold:** Veiviser for «Bygg Uten a Søke» - tilbygg, bod, sykkelbod, vedbod, søppelskur.
- **Relevans:** Utfyller garasje-veiviseren for andre unntakstyper under SAK10 kap. 4.

### DirektoratetForByggkvalitet/dibk-stort-bygge

- **URL:** https://github.com/DirektoratetForByggkvalitet/dibk-stort-bygge
- **JSON-fil:** `src/api/stort-bygge.json`
- **Innhold:** Veiviser for «Hvor stort kan du bygge?» Beregningslogikk for utnyttelsesgrad.
- **Relevans:** Maskinlesbar logikk for arealberegning og planbestemmelser.

### DirektoratetForByggkvalitet/dibk-ansvarsrett

- **URL:** https://github.com/DirektoratetForByggkvalitet/dibk-ansvarsrett
- **Sprak:** TypeScript
- **Innhold:** Veiviser for «Erklære ansvar». Beslutningstre for ansvarsrett.
- **Relevans:** Direkte relevant for ansvarsbelegging-skillen. Kan sammenlignes med egne ansvarsbeleggingsprofiler.

### DirektoratetForByggkvalitet/dibk-prodok-sjekkliste

- **URL:** https://github.com/DirektoratetForByggkvalitet/dibk-prodok-sjekkliste
- **Innhold:** Veiviser for produktdokumentasjon-sjekkliste. Støtter deep-linking til spesifikke produkttyper.
- **Relevans:** Referanse for DOK-forskriften og byggevarekrav.

### DirektoratetForByggkvalitet/tilsynsapp

- **URL:** https://github.com/DirektoratetForByggkvalitet/tilsynsapp
- **Sprak:** PHP
- **Innhold:** Tilsynsapp for byggesaker. Inneholder sjekklister og oversettelser som JSON- og Excel-filer i mappen `source_material/`. Henter data fra `app-api.dibk.no` via REST-kall.
- **Maskinlesbart:** JSON-sjekklister for byggesaktilsyn. Excel-versjoner av samme data.
- **Relevans:** Tilsynssjekklister kan brukes som referanse for hva kommuner faktisk kontrollerer.

-----

## 3. Kartverket / matrikkel / eiendomsdata

### iaasen/matrikkel

- **URL:** https://github.com/iaasen/matrikkel
- **Packagist:** https://packagist.org/packages/iaasen/matrikkel
- **Sprak:** PHP 8.2+ (GPL-3.0)
- **Innhold:** Ferdig klientbibliotek for Kartverkets Matrikkel SOAP API. Inkluderer MySQL-databaseskjema for lokal lagring av matrikkeldata.
- **Maskinlesbart:** SQL-skjema med felter for kommunenummer, gardsnummer, bruksnummer, festenummer, seksjonsnummer, koordinater, adressetekst, postnummer.
- **Status:** Aktivt vedlikeholdt (sist oppdatert juni 2025, v1.1.04).
- **Relevans:** Klar til bruk for eiendoms- og nabooppslag. Krever Kartverket-avtale for API-tilgang.

### telemarkfylke/azf-matrikkel-proxy

- **URL:** https://github.com/telemarkfylke/azf-matrikkel-proxy
- **Sprak:** JavaScript
- **Innhold:** Azure Functions REST-proxy for Matrikkel SOAP API. Oversetter SOAP til REST/JSON.
- **Relevans:** Mønster for a gjøre Matrikkel-API tilgjengelig som moderne REST-tjeneste.

### Trondheim-kommune/flod_matrikkel_address_restapi

- **URL:** https://github.com/Trondheim-kommune/flod_matrikkel_address_restapi
- **Sprak:** Java
- **Innhold:** REST-wrapper pa Matrikkel SOAP API for adresse- og bygningssøk.
- **Status:** Dormant, men verdifull som referanseimplementasjon.

### kartverket/etinglysing-tjenester

- **URL:** https://github.com/kartverket/etinglysing-tjenester
- **Innhold:** Innsynstjenester for grunnboken i system for elektronisk tinglysing.
- **Relevans:** Hjemmelshaver-oppslag (hvem eier eiendommen).

### kartverket/eksempelklient-etinglysing-altinn

- **URL:** https://github.com/kartverket/eksempelklient-etinglysing-altinn
- **Sprak:** Java/Gradle
- **Innhold:** Eksempelklient for innsending til elektronisk tinglysing via Altinn formidlingstjeneste. Inneholder WSDL-er og skjemafiler.
- **Relevans:** Referanseimplementasjon for Altinn-integrasjon generelt. Viser mønster for SOAP-basert Altinn-kommunikasjon.

### kartverket/fyba

- **URL:** https://github.com/kartverket/fyba
- **Sprak:** C
- **Innhold:** Bibliotek for lesing/skriving av SOSI-format (norsk geodataformat).
- **Relevans:** Nødvendig dersom du skal jobbe med eiendomskart-teig i SOSI-format fra Geonorge.

-----

## 4. Norkart (kart, adressesøk, eiendomsdata)

### Norkart/API-documentation

- **URL:** https://github.com/Norkart/API-documentation
- **Innhold:** Dokumentasjon, kodeeksempler og tutorials for Norkarts offentlige APIer. Dekker fritekstsøk (adresse/matrikkel), eiendomsdata, bakgrunnskart (WMS), og mer.
- **Autentisering:** API-nøkkel som URL-parameter.
- **Demo:** Norkart API Demo med minimalistisk kartapplikasjon.
- **Relevans:** Alternativ datakilde for adresse- og eiendomssøk. Kommersiell tjeneste med API-nøkkel.

### Norkart/Webatlas.API-AddressSearch-demo

- **URL:** https://github.com/Norkart/Webatlas.API-AddressSearch-demo
- **Sprak:** JavaScript
- **Innhold:** Demo for raskt adressesøk med Typeahead.js og kart-integrasjon.
- **Relevans:** UI-mønster for adresseoppslag i byggesøknad-frontend.

### Norkart/L.TileLayer.Webatlas

- **URL:** https://github.com/Norkart/L.TileLayer.Webatlas
- **Sprak:** JavaScript
- **Innhold:** Leaflet-plugin for Norkarts bakgrunnskart.
- **Relevans:** Kartvisning i byggesak-UI.

-----

## 5. Altinn 3 (digital infrastruktur, nabovarsel-distribusjon)

### Altinn/altinn-studio

- **URL:** https://github.com/Altinn/altinn-studio
- **Sprak:** C#/.NET, React (MIT-lisens)
- **Innhold:** Neste generasjons Altinn-plattform (Altinn 3) for utvikling og hosting av digitale tjenester. Open source.
- **Relevans:** Fellestjenester BYGG migrerer til Altinn 3. Forstaelse av plattformen er viktig for fremtidig digital nabovarsel-integrasjon.
- **Docs:** https://docs.altinn.studio/

### Altinn/altinn-studio-docs

- **URL:** https://github.com/Altinn/altinn-studio-docs
- **Innhold:** Komplett dokumentasjon for Altinn 3, inkludert API-referanser for Notifications, Correspondence, Events, Storage og Authorization.
- **Relevans:** Primærkilde for a forstå Altinn 3 APIer som Fellestjenester BYGG vil bruke.

### Altinn/altinn2-convert

- **URL:** https://github.com/Altinn/altinn2-convert
- **Innhold:** CLI-verktøy for konvertering av Altinn 2 rapporteringstjenester til Altinn 3 apper.
- **Relevans:** Relevant for migreringsplanlegging (Altinn 2 stenges juni 2026).

-----

## 6. Masseutsendelse / kommunal integrasjon

### vtfk/azf-masseutsendelse-api

- **URL:** https://github.com/vtfk/azf-masseutsendelse-api
- **Sprak:** JavaScript
- **Innhold:** API for masseutsendelse som integrerer matrikkeldata med PDF-generering. Utviklet av Vestfold og Telemark fylkeskommune.
- **Relevans:** Direkte relevant mønster for nabovarsling - viser hvordan matrikkeldata kobles til masseutsendelse med dokumentgenerering.

-----

## 7. Arkivering og offentlig sektor

### arkivverket/noark5-tjenestegrensesnitt-standard

- **URL:** https://github.com/arkivverket/noark5-tjenestegrensesnitt-standard
- **Innhold:** Noark 5 REST-API-standard for norsk offentlig arkivering.
- **Relevans:** Relevant dersom systemet skal produsere arkivverdig dokumentasjon som kan overføres til kommunale arkivsystemer.

-----

## 8. Apne datatjenester (ingen GitHub-repo, men viktige APIer)

### Lovdata API

- **URL:** https://api.lovdata.no/
- **Innhold:** Offisielt API for gjeldende norske lover og forskrifter. Daglig oppdatert. NLOD 2.0-lisens.
- **Format:** XML (tar.bz2-arkiver)
- **Relevans:** Primærkilde for maskinlesbar lovtekst.

### Kartverket Adresse REST API (åpent, gratis)

- **URL:** https://ws.geonorge.no/adresser/v1/
- **Innhold:** Adressesøk, punkt-radius-oppslag, returnerer koordinater og matrikkelnummer.
- **Relevans:** Gratis naboidentifikasjon basert pa adresse.

### Geonorge Eiendomskart Teig WFS (åpent, gratis)

- **URL:** https://wfs.geonorge.no/skwms1/wfs.matrikkelen-eiendomskart-teig
- **Innhold:** Eiendomsgrenser som vektordata (GML). Daglig oppdatert.
- **Format:** GeoJSON, GML, SOSI, FGDB (nedlastbar); WFS (API)
- **Relevans:** Romlig identifikasjon av naboeiendommer (ST_Touches/ST_Intersects).

### DiBK Fellestjenester BYGG Wiki

- **URL:** https://dibk.atlassian.net/wiki/spaces/FB/
- **Innhold:** Teknisk dokumentasjon for Fellestjenester BYGG, inkludert nabovarsel-distribusjon, regelverksmotor, vedleggsstruktur.
- **Relevans:** Primærkilde for forstaelse av digital byggesøknad-infrastruktur.

### DiBK app-api.dibk.no

- **URL:** https://app-api.dibk.no
- **Innhold:** REST API med tilsynssjekklister og oversettelser i JSON-format.
- **Relevans:** Maskinlesbare sjekklister for byggesaktilsyn.

-----

## Bruksnotater

**Prioriterte repoer for umiddelbar nytte:**

1. `cloveras/lovdata2` - pbl./SAK10/TEK17 i Markdown/JSON
1. DiBK-veiviserne (bruksendring, bus-garasje, ansvarsrett) - beslutningslogikk i JSON
1. `iaasen/matrikkel` - eiendoms- og nabooppslag
1. `vtfk/azf-masseutsendelse-api` - masseutsendelsesmønster
1. `tilsynsapp` - tilsynssjekklister i JSON/Excel

**Tilgangskrav:**

- Lovdata API: Åpent, NLOD 2.0
- Geonorge adresse/eiendomskart: Åpent, gratis
- Kartverket Matrikkel-API: Krever forretningsavtale (gratis data)
- Norkart APIer: Krever API-nøkkel (kommersiell)
- Altinn 3 / Fellestjenester BYGG: Krever DiBK-konsesjon for nabovarsel

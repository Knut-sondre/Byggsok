#!/usr/bin/env python3
"""
Oppdaterer frontmatter for 21 rundskriv med presise §-koblinger,
validerte temaer og departementets tolkningsbidrag.

Basert på juridisk analyse av hvert dokument (LLM-klassifisering).
"""
import yaml
import re
from pathlib import Path

BASE = Path('/home/user/Byggsok')


def update_doc(filepath, new_related, new_topics, new_conclusions):
    path = BASE / filepath
    text = path.read_text(encoding='utf-8')
    if not text.startswith('---'):
        print(f'SKIP: {filepath}')
        return
    m = re.search(r'^---\s*$', text[3:], re.MULTILINE)
    if not m:
        print(f'SKIP (no end): {filepath}')
        return
    fm_end = 3 + m.end()
    fm = yaml.safe_load(text[3:3 + m.start()])
    body = text[fm_end:]
    fm['related'] = new_related
    fm['topics'] = new_topics
    if new_conclusions:
        fm['conclusions'] = new_conclusions
    new_fm = yaml.dump(
        fm,
        allow_unicode=True,
        default_flow_style=False,
        sort_keys=False,
        width=120,
    )
    path.write_text(f'---\n{new_fm}---\n{body}', encoding='utf-8')
    print(f'OK: {Path(filepath).name} ({len(new_related)} related, {len(new_topics)} topics)')


# ============================================================
# 1. H-01/06 Opparbeidelse
# Veileder om pbl 1985 § 67 → pbl 2008 §§ 18-1, 27-1–27-4.
# Departementet veileder om opparbeidelseskravet, refusjonsregler
# og tilknytning av vei, vann og avløp som vilkår for tillatelse.
# ============================================================
update_doc(
    'data/rundskriv/h-01-06-opparbeidelse.md',
    new_related=[
        'pbl-18-1',
        'pbl-27-1',
        'pbl-27-2',
        'pbl-27-3',
        'pbl-27-4',
        'pbl-18-2',
        'pbl-18-3',
    ],
    new_topics=[
        'infrastruktur-tilknytning',
        'rekkefolgekrav',
    ],
    new_conclusions=[
        'Opparbeidelseskravet i § 18-1 er et materiellt vilkår for byggetillatelse — '
        'kommunen kan ikke gi tillatelse før vei, vann og avløp er sikret opparbeidet til og langs tomten.',
        'Refusjonsreglene (§§ 18-2–18-3) fordeler kostnadene forholdsmessig etter nytte '
        'mellom eiendommer som nyter godt av tiltaket.',
        'Prinsippene fra pbl 1985 § 67 er videreført uendret i pbl 2008 — '
        'eldre rettspraksis og forvaltningspraksis er fortsatt relevant.',
    ],
)

# ============================================================
# 2. H-03/01 Ulovlighetsoppfølging
# Veileder om pbl 1985 kap. XIX → pbl 2008 kap. 32.
# Dekker pålegg om retting (§ 32-3), tvangsmulkt (§ 32-5),
# overtredelsesgebyr (§ 32-8), straff (§ 32-9) og tilbaketrekking
# av ansvarsrett (§ 32-10). § 32-1 gir overordnet ramme.
# ============================================================
update_doc(
    'data/rundskriv/h-03-01-ulovlighetsoppfoelging.md',
    new_related=[
        'pbl-32-1',
        'pbl-32-3',
        'pbl-32-4',
        'pbl-32-5',
        'pbl-32-8',
        'pbl-32-9',
        'pbl-32-10',
    ],
    new_topics=[
        'ulovlighetsoppfoelging',
        'ansvarsrett',
        'tilsyn',
    ],
    new_conclusions=[
        'Forholdsmessighetsprinsippet er avgjørende ved valg av sanksjon: '
        'kommunen skal velge det mildeste virkemiddelet som er tilstrekkelig '
        '(retting → tvangsmulkt → overtredelsesgebyr → straff).',
        'Overtredelsesgebyr etter § 32-8 er en administrativ sanksjon i EMK-forstand '
        '(straffetiltalte i konvensjonsrettslig forstand) — skyldkrav gjelder.',
        'Rundskrivet er fortsatt det mest detaljerte om ulovlighetsoppfølging og '
        'gjelder fullt ut for pbl 2008 kap. 32, som viderfører prinsippene fra 1985-loven.',
    ],
)

# ============================================================
# 3. H-05/02 Utbyggingsavtaler
# Veileder om utbyggingsavtaler — skrevet før lovfesting i kap. 17 (2005),
# men de rettslige prinsippene om forholdsmessighet og saklig sammenheng
# er lovfestet i §§ 17-1 til 17-5 og er fortsatt gyldige.
# ============================================================
update_doc(
    'data/rundskriv/h-05-02-utbyggingsavtaler.md',
    new_related=[
        'pbl-17-1',
        'pbl-17-2',
        'pbl-17-3',
        'pbl-17-4',
        'pbl-17-5',
    ],
    new_topics=[
        'rekkefolgekrav',
        'infrastruktur-tilknytning',
        'utbyggingsavtale',
    ],
    new_conclusions=[
        'Kommunens krav i utbyggingsavtaler må ha saklig sammenheng med utbyggingen '
        'og kostnadene må stå i rimelig forhold til utbyggingens belastning på infrastruktur.',
        'Deloppfyllelse av rekkefølgekrav er ikke tilstrekkelig — hele rekkefølgekravet '
        'må være oppfylt før byggetillatelse kan gis.',
        'Utbyggingsavtaler kan ikke benyttes som skjult beskatning — '
        'kommunen bærer bevisbyrden for at kravene er forholdsmessige.',
    ],
)

# ============================================================
# 4. H-07/97 Estetikk
# Veileder om pbl 1985 § 74 nr. 2 → pbl 2008 § 29-2 (visuelle kvaliteter).
# Behandler også § 29-1 (TEK-krav) og planbestemmelser.
# Departementet klargjør at «god byggeskikk» vurderes lokalt.
# ============================================================
update_doc(
    'data/rundskriv/h-07-97-estetikk.md',
    new_related=[
        'pbl-29-2',
        'pbl-29-1',
        'pbl-11-9',
        'pbl-12-7',
    ],
    new_topics=[
        'estetikk',
        'plankrav',
        'saksbehandling',
    ],
    new_conclusions=[
        'Begrepet «god byggeskikk» i § 29-2 skal defineres lokalt av kommunen — '
        'det finnes ingen nasjonal standard.',
        'Estetikkvurderingen etter § 29-2 er rettsanvendelsesskjønn, '
        'ikke fritt forvaltningsskjønn — kommunen må begrunne vurderingen konkret '
        'og den kan overprøves av klageinstansen.',
        'Kommunen kan fastsette konkrete estetikkrav i reguleringsplan (§ 12-7) '
        'og i kommuneplanens arealdel (§ 11-9) som supplement til lovens generelle regel.',
    ],
)

# ============================================================
# 5. H-1/10 Byggesaksdelen
# Hoveddokument for ny pbl byggesaksdel (ikrafttreden 1. juli 2010).
# Dekker bredt: §§ 1-6, 20-1–20-5, 21-serien, 22-serien, 23-serien,
# 24-serien, 26-1, 29-1, 29-4, 29-5, 30-1, 31-1, 31-2.
# Existing related er allerede svært dekkende — behold og legg til §§ som mangler.
# ============================================================
update_doc(
    'data/rundskriv/h-1-10-byggesaksdelen.md',
    new_related=[
        'pbl-1-6',
        'pbl-20-1',
        'pbl-20-2',
        'pbl-20-3',
        'pbl-20-4',
        'pbl-20-5',
        'pbl-21-1',
        'pbl-21-2',
        'pbl-21-4',
        'pbl-21-6',
        'pbl-21-7',
        'pbl-21-9',
        'pbl-21-10',
        'pbl-22-1',
        'pbl-23-1',
        'pbl-23-3',
        'pbl-23-6',
        'pbl-23-7',
        'pbl-24-1',
        'pbl-24-2',
        'pbl-26-1',
        'pbl-29-1',
        'pbl-29-4',
        'pbl-29-5',
        'pbl-30-1',
        'pbl-31-1',
        'pbl-31-2',
    ],
    new_topics=[
        'saksbehandling',
        'soknadsplikt',
        'unntak-soknadsplikt',
        'ansvarsrett',
        'ferdigattest',
        'tilsyn',
        'tiltaksklasse',
        'rammetillatelse',
        'igangsettingstillatelse',
    ],
    new_conclusions=[
        'Tiltaksbegrepet i § 1-6 er videre enn søknadsplikten i kap. 20 — '
        'alle tiltak er regulert av loven, men ikke alle er søknadspliktige.',
        'Eldre rundskriv fra pbl 1985 er fortsatt aktuelle i den utstrekning '
        'de passer med pbl 2008 — de erstattes ikke av H-1/10 med mindre dette uttrykkelig fremgår.',
        'Klagebehandling over byggesaker er delegert til Statsforvalteren (tidl. Fylkesmannen) '
        'og er ikke lenger departementets oppgave.',
    ],
)

# ============================================================
# 6. H-13/03 Tidsfrister
# Veileder om innføring av 12-ukersfristen i byggesaker.
# § 21-7 er den sentrale bestemmelsen — viderefører reglene fra 1985-loven.
# Kortere frist for enkle tiltak.
# ============================================================
update_doc(
    'data/rundskriv/h-13-03-tidsfrister.md',
    new_related=[
        'pbl-21-7',
        'pbl-21-2',
        'pbl-21-4',
    ],
    new_topics=[
        'saksbehandling',
        'gebyr',
    ],
    new_conclusions=[
        '12-ukersfristen løper fra det tidspunkt søknaden er komplett — '
        'kommunen har meldeplikt om mangler uten ugrunnet opphold.',
        'Flere tiltak klassifiseres som «enkle tiltak» med kortere behandlingsfrist (3 uker), '
        'begrenset til saker uten dispensasjon og uten nabomerknader som krever særskilt vurdering.',
        'Bestemmelsene er videreført i pbl 2008 § 21-7 — prinsippene fra H-13/03 gjelder fortsatt.',
    ],
)

# ============================================================
# 7. H-13/04 Tidsfrister og sanksjoner
# Utfyller H-13/03. Presiserer vilkår for 12-ukersfristen
# og gebyrreduksjon ved fristoverskridelse. § 21-7.
# ============================================================
update_doc(
    'data/rundskriv/h-13-04-tidsfrister-sanksjoner.md',
    new_related=[
        'pbl-21-7',
        'pbl-21-2',
    ],
    new_topics=[
        'saksbehandling',
        'gebyr',
    ],
    new_conclusions=[
        '12-ukersfristen gjelder kun «rene» byggesaker i samsvar med gjeldende plan — '
        'saker som krever dispensasjon faller utenfor fristen.',
        '25 % gebyrreduksjon per uke fristen overskrides er automatisk — '
        'søker trenger ikke å kreve den særskilt.',
        'Kommunen kan ikke kreve gebyr etter langvarig fristoverskridelse — '
        'maksimumsregelen begrenser kommunens gebyrinnkreving.',
    ],
)

# ============================================================
# 8. H-14/02 Ekspropriasjon
# Veileder om ekspropriasjonshjemmelen — pbl 1985 → pbl 2008 § 16-2.
# Veileder også om saksbehandling (§ 16-3), frivillig avtale (§ 16-5)
# og forholdet til oreigningsloven.
# ============================================================
update_doc(
    'data/rundskriv/h-14-02-ekspropriasjon.md',
    new_related=[
        'pbl-16-2',
        'pbl-16-3',
        'pbl-16-5',
        'pbl-15-2',
    ],
    new_topics=[
        'reguleringsplan',
        'plankrav',
        'innlosning',
    ],
    new_conclusions=[
        'Ekspropriasjon etter § 16-2 krever vedtatt reguleringsplan — '
        'det kan bare eksproprieres til gjennomføring av areal som er avsatt i reguleringsplanen.',
        'Forholdsmessighetsprinsippet gjelder: mildere virkemidler (frivillig kjøp, '
        'makeskifte) skal vurderes og forsøkes før ekspropriasjon.',
        'Grunneier har krav på full erstatning etter Grunnloven § 105 — '
        'erstatningen fastsettes ved rettslig skjønn og markedsverdien legges til grunn.',
    ],
)

# ============================================================
# 9. H-17/92 Klage og utsatt iverksetting
# Veileder om forvaltningsloven § 42 ved klage på byggetillatelse.
# §§ 21-4 og 21-6 er de relevante pbl-bestemmelsene.
# § 1-9 (forholdet til forvaltningsloven) er relevant bakgrunn.
# ============================================================
update_doc(
    'data/rundskriv/h-17-92-klage-utsatt-iverksetting.md',
    new_related=[
        'pbl-21-4',
        'pbl-21-6',
        'pbl-1-9',
    ],
    new_topics=[
        'saksbehandling',
        'klage',
    ],
    new_conclusions=[
        'Byggetillatelse (§ 21-4) kan iverksettes straks etter vedtak — '
        'tiltakshaver trenger ikke vente til klagefristen er utløpt.',
        'Igangsetter tiltakshaver bygging under klagebehandling, skjer dette på '
        'eget ansvar — kommunen er ikke erstatningsansvarlig dersom klagen fører frem.',
        'Beslutning om utsatt iverksetting (fvl. § 42) er ikke et enkeltvedtak '
        'og kan ikke påklages — men beslutningen skal begrunnes i sakens konkrete forhold.',
    ],
)

# ============================================================
# 10. H-2/14 Innsigelse
# Retningslinjer for innsigelse i plansaker. Primært §§ 5-4, 5-5, 5-6.
# Relevant for dispensasjon fordi innsigelsesgrunnene (nasjonale/regionale
# interesser) også begrenser dispensasjonsadgangen etter § 19-2.
# Kryss-doc-ref til spr-strandsonen bevares.
# ============================================================
update_doc(
    'data/rundskriv/h-2-14-innsigelse.md',
    new_related=[
        'pbl-5-4',
        'pbl-5-5',
        'pbl-5-6',
        'pbl-19-1',
        'pbl-19-2',
        'spr-strandsonen',
    ],
    new_topics=[
        'innsigelse',
        'dispensasjon',
        'strandsone',
        'naturfare',
        'statlig-planlegging',
    ],
    new_conclusions=[
        'Innsigelse skal bare fremmes ved nasjonale eller vesentlige regionale interesser — '
        'kommunalt selvstyre tillegges vekt og tidlig dialog foretrekkes fremfor innsigelse.',
        'Innsigelsesgrunnene angir hva som er «nasjonale eller regionale interesser» '
        'i § 19-2 — negativ uttalelse fra innsigelsesmyndighet tilsier stor varsomhet '
        'med dispensasjon i samme sak.',
        'Rundskrivet erstatter T-2/09 som retningslinje for innsigelse og '
        'samordner statlige innsigelsesmyndigheters praksis.',
    ],
)

# ============================================================
# 11. H-20/95 Samlerundskriv
# Samler eldre rundskriv om byggesaksbehandling under pbl 1985.
# Dekker søknadsplikt (§ 20-1), avstandskrav (§ 29-4),
# nabovarsling (§ 21-3) og klagebehandling (§ 21-6, § 1-9).
# ============================================================
update_doc(
    'data/rundskriv/h-20-95-samlerundskriv.md',
    new_related=[
        'pbl-20-1',
        'pbl-20-2',
        'pbl-29-4',
        'pbl-21-3',
        'pbl-21-6',
        'pbl-1-9',
    ],
    new_topics=[
        'saksbehandling',
        'soknadsplikt',
        'avstand-hovedregel',
        'nabovarsling',
    ],
    new_conclusions=[
        'Samlerundskrivet gir en samlet oversikt over byggesaksbehandlingen etter pbl 1985 — '
        'prinsippene er i stor grad videreført i pbl 2008.',
        'Grensedragning mellom søknadspliktige og ikke-søknadspliktige tiltak '
        'ble i 1995 fastsatt gjennom meldeplikt — nå erstattet av søknadsfritak i SAK10 kap. 4.',
        '4-metersregelen (§ 29-4) og nabovarslingsplikten (§ 21-3) er videreført uendret.',
    ],
)

# ============================================================
# 12. H-4/21 Ladepunkter
# Veileder om ladepunkter/ladestasjoner for elbiler og pbl.
# § 20-1 (søknadsplikt), § 20-2 (unntak) og § 1-6 (tiltaksbegrepet).
# Frittstående ladepunkt er ikke tiltak etter pbl.
# ============================================================
update_doc(
    'data/rundskriv/h-4-21-ladepunkter.md',
    new_related=[
        'pbl-1-6',
        'pbl-20-1',
        'pbl-20-2',
        'pbl-20-5',
    ],
    new_topics=[
        'soknadsplikt',
        'unntak-soknadsplikt',
        'tiltaksbegrep',
        'parkering',
    ],
    new_conclusions=[
        'Frittstående ladepunkt (ladestolpe e.l.) er ikke et tiltak etter § 1-6 '
        'og utløser dermed ingen søknadsplikt etter § 20-1.',
        'Større ladestasjoner med tak, bygg eller mange ladepunkter kan utgjøre '
        'et søknadspliktig tiltak — vurderingen avhenger av omfang og påvirkning på omgivelsene.',
        'Ladestasjoner anses som nødvendig teknisk utrustning til parkering '
        'og kan etableres der arealplan åpner for parkering — '
        'uten krav om planendring for ordinære installasjoner.',
    ],
)

# ============================================================
# 13. H-5/18 Samfunnssikkerhet
# Dekker §§ 4-3, 11-8, 12-6, 28-1, 28-2, 28-3 og TEK17 kap. 7.
# § 28-1 er sikkerhetsventil uavhengig av planstatus.
# ============================================================
update_doc(
    'data/rundskriv/h-5-18-samfunnssikkerhet.md',
    new_related=[
        'pbl-4-3',
        'pbl-11-8',
        'pbl-12-6',
        'pbl-28-1',
        'pbl-28-2',
        'pbl-28-3',
    ],
    new_topics=[
        'naturfare',
        'plankrav',
        'konsekvensutredning',
        'hensynssone',
        'saksbehandling',
    ],
    new_conclusions=[
        '§ 28-1 er en materiell sikkerhetsventil som gjelder uavhengig av planstatus — '
        'kommunen kan nekte tillatelse selv om tiltaket er i samsvar med vedtatt plan '
        'dersom det foreligger fare for liv og helse.',
        '§ 28-1 gjelder også for søknadsfrie tiltak — '
        'tiltakshaver har selvstendig ansvar for å sikre at grunn er tilstrekkelig sikker.',
        'Naturfare skal primært avklares gjennom hensynssoner i arealplan (§§ 4-3 og 11-8) — '
        'kun unntaksvis gjennom enkeltsaksbehandling.',
    ],
)

# ============================================================
# 14. H-50/93 Skilt og reklame
# Veileder om pbl 1985 § 107 → pbl 2008 § 30-3.
# Dekker søknadsplikt, kommunale vedtekter og estetikkvurdering.
# § 29-2 (estetikk) er relevant ved vurdering av tilpasning.
# ============================================================
update_doc(
    'data/rundskriv/h-50-93-skilt-reklame.md',
    new_related=[
        'pbl-30-3',
        'pbl-29-2',
        'pbl-20-1',
        'pbl-32-3',
        'pbl-32-5',
    ],
    new_topics=[
        'estetikk',
        'soknadsplikt',
        'ulovlighetsoppfoelging',
        'saksbehandling',
    ],
    new_conclusions=[
        'Skilt og reklameinnretninger er som hovedregel søknadspliktige etter § 20-1 '
        'jf. § 30-3 — kun helt underordnede skilt (adresseskilt, navneskilt) er fritatt.',
        'Kommunen kan vedta bindende bestemmelser om skilt og reklame i reguleringsplan '
        '— disse kan gi mer konkrete krav enn lovens generelle estetikkregel i § 29-2.',
        'Ulovlig oppsatte skilt kan pålegges fjernet (§ 32-3) og tvangsmulkt '
        'kan ilegges ved manglende etterlevelse (§ 32-5).',
    ],
)

# ============================================================
# 15. H-6/17 Lovendringer 2017
# Omtaler lovendringer i 2017: jordvern inn i § 19-2,
# presisering av § 21-7 og overtredelsesgebyr (§ 32-8).
# ============================================================
update_doc(
    'data/rundskriv/h-6-17-lovendringer.md',
    new_related=[
        'pbl-19-2',
        'pbl-21-7',
        'pbl-32-8',
    ],
    new_topics=[
        'dispensasjon',
        'saksbehandling',
        'ulovlighetsoppfoelging',
    ],
    new_conclusions=[
        'Jordvern er ved lovendring 2017 tilføyd som et selvstendig og tungtveiende hensyn '
        'i dispensasjonsvurderingen etter § 19-2 — '
        'dyrka og dyrkbar jord skal tillegges særlig vekt ved dispensasjon fra planer.',
        'Fristen for behandling av rammetillatelse etter § 21-7 er presisert: '
        'fristen beregnes fra komplett søknad om rammetillatelse, ikke fra igangsettingstillatelse.',
        'Vilkårene for overtredelsesgebyr etter § 32-8 er tydeliggjort, '
        'særlig skyldkravet (forsett eller uaktsomhet).',
    ],
)

# ============================================================
# 16. H-6/18 Kystnære sjøområder
# Veileder om samordning av pbl med sektorlovgivning i kyst/sjø.
# §§ 1-8 (byggeforbud), 11-7 (arealformål i sjø), 12-5 (reguleringsplan i sjø).
# Dispensasjon (§§ 19-1, 19-2) er relevant ved ønsker om bygging i strandsonen.
# ============================================================
update_doc(
    'data/rundskriv/h-6-18-kystnaere-sjoomraader.md',
    new_related=[
        'pbl-1-8',
        'pbl-11-7',
        'pbl-12-5',
        'pbl-19-1',
        'pbl-19-2',
        'pbl-11-8',
    ],
    new_topics=[
        'strandsone',
        'plankrav',
        'reguleringsplan',
        'kommuneplan',
        'dispensasjon',
    ],
    new_conclusions=[
        'Avklaring av arealbruk i strandsonen og kystnære sjøområder skal skje '
        'gjennom arealplan — ikke gjennom dispensasjon fra § 1-8.',
        'Kommuneplanens arealdel kan fastsette arealformål i sjøområder ut til '
        'én nautisk mil utenfor grunnlinjen etter § 11-7.',
        'Streng dispensasjonspraksis gjelder i 100-metersbeltet — '
        'differensiert etter press på arealene i tråd med SPR strandsonen.',
    ],
)

# ============================================================
# 17. H-8/15 Avstandskrav
# Hoveddokument om § 29-4. Dekker 4-metersregelen, H/2-regelen,
# unntak ved nabosamtykke (3. ledd bokstav a) og
# frittliggende småbygg ≤50 m² (3. ledd bokstav b).
# ============================================================
update_doc(
    'data/rundskriv/h-8-15-avstandskrav.md',
    new_related=[
        'pbl-29-4',
        'pbl-19-1',
        'pbl-19-2',
    ],
    new_topics=[
        'avstand-hovedregel',
        'avstand-spesialtiltak',
        'frittliggende-smaabygg',
        'nabosamtykke-plassering',
        'dispensasjon',
    ],
    new_conclusions=[
        '4-metersregelen i § 29-4 andre ledd gjelder hele byggverket, '
        'inkludert konstruksjoner under terreng — kjeller og grunnmur telles med.',
        'For byggverk over 8 meters høyde er avstandskravet minst H/2 '
        '(halvparten av byggets høyde), der H/2 overstiger 4 meter.',
        'Unntak for frittliggende småbygg (3. ledd bokstav b) gjelder kun '
        'frittliggende byggverk ≤50 m² BRA — tilbygg til eksisterende bygning '
        'faller utenfor unntaket.',
    ],
)

# ============================================================
# 18. SPR strandsonen
# Statlige planretningslinjer fastsatt ved kgl.res. 25. mars 2011.
# Primært tilknyttet § 1-8 (byggeforbud 100-metersbeltet) og
# §§ 19-1, 19-2 (dispensasjon). Naturmangfoldloven §§ 8-12 er tverrgående.
# Kryss-doc-ref til nml-kap2-prinsipper bevares.
# ============================================================
update_doc(
    'data/rundskriv/spr-strandsonen.md',
    new_related=[
        'pbl-1-8',
        'pbl-19-1',
        'pbl-19-2',
        'pbl-11-8',
        'pbl-6-1',
        'nml-kap2-prinsipper',
    ],
    new_topics=[
        'strandsone',
        'dispensasjon',
        'statlig-planlegging',
        'naturfare',
        'medvirkning',
    ],
    new_conclusions=[
        'Dispensasjon fra § 1-8 (byggeforbud i 100-metersbeltet) krever '
        'at begge vilkårene i § 19-2 er oppfylt — '
        'jo høyere press på arealene (sone 1), desto strengere dispensasjonspraksis.',
        'Naturmangfoldlovens aktsomhetsprinsipper (§§ 8-12) skal alltid vurderes '
        'ved dispensasjon i strandsonen — kumulativ belastning skal tillegges vekt.',
        'Kommunene oppfordres til å løse strandsonebehovet gjennom plan (kommuneplan/reguleringsplan) '
        'fremfor enkeltvis dispensasjon — gjentatte dispensasjoner i samme område '
        'bør utløse planendring.',
    ],
)

# ============================================================
# 19. T-2/09 Plandelen
# Hoveddokument for ny plandel i pbl 2008 (ikrafttreden 1. juli 2009).
# Dekker kap. 11 (kommuneplan), kap. 12 (reguleringsplan), kap. 19 (dispensasjon)
# og § 1-8 (strandsone). Existing related er allerede komplett.
# ============================================================
update_doc(
    'data/rundskriv/t-2-09-plandelen.md',
    new_related=[
        'pbl-1-6',
        'pbl-1-8',
        'pbl-11-5',
        'pbl-11-7',
        'pbl-11-8',
        'pbl-11-9',
        'pbl-11-10',
        'pbl-11-11',
        'pbl-12-1',
        'pbl-12-4',
        'pbl-12-6',
        'pbl-12-7',
        'pbl-12-12',
        'pbl-12-14',
        'pbl-19-1',
        'pbl-19-2',
        'pbl-19-4',
    ],
    new_topics=[
        'plankrav',
        'strandsone',
        'dispensasjon',
        'reguleringsplan',
        'kommuneplan',
        'hensynssone',
        'konsekvensutredning',
    ],
    new_conclusions=[
        'Dispensasjonsvilkårene i § 19-2 er kumulative: '
        'hensynene bak bestemmelsen det dispenseres fra må ikke bli vesentlig tilsidesatt, '
        'OG fordelene ved dispensasjon må være klart større enn ulempene.',
        'Hensynssoner (§ 11-8) er et nytt planverktøy i pbl 2008 som erstatter '
        'eldre båndleggingsbestemmelser — de kan brukes til å ivareta fare, '
        'friluftsliv, infrastruktur og bevaring på tvers av arealformål.',
        'Byggeforbudet i § 1-8 er videreført og skjerpet i ny pbl — '
        'avklaring av arealbruk i strandsonen skal primært skje gjennom plan.',
    ],
)

# ============================================================
# 20. T-2/16 Miljøforvaltningen
# Innsigelsespraksis for miljøinteresser. §§ 5-4 (innsigelse),
# 1-8 (strandsone). Fra KLD (ikke KDD).
# Kryss-ref til spr-strandsonen er naturlig å inkludere.
# ============================================================
update_doc(
    'data/rundskriv/t-2-16-miljoforvaltningen.md',
    new_related=[
        'pbl-5-4',
        'pbl-5-5',
        'pbl-5-6',
        'pbl-1-8',
        'pbl-19-2',
        'spr-strandsonen',
    ],
    new_topics=[
        'innsigelse',
        'strandsone',
        'naturfare',
        'statlig-planlegging',
        'dispensasjon',
    ],
    new_conclusions=[
        'Innsigelse fra miljøforvaltningen (Statsforvalter, Miljødirektoratet, '
        'Riksantikvaren, NVE) begrenses til saker der nasjonale eller vesentlige '
        'regionale miljøinteresser er truet.',
        'Strandsone i pressområder (100-metersbeltet langs sjøen, jf. § 1-8) er '
        'en prioritert innsigelsesgrunn for miljøforvaltningen.',
        'Biologisk mangfold, kulturminner og friluftsliv er de tre '
        'hovedkategoriene for miljøforvaltningens innsigelseskompetanse.',
    ],
)

# ============================================================
# 21. T-3/07 Friluftsloven
# Veiledning om friluftsloven, med fokus på strandsonen.
# Primært koblet til § 1-8 (byggeforbud) og § 19-2 (dispensasjon
# i strandsonen). Friluftsloven utfyller pbl.
# ============================================================
update_doc(
    'data/rundskriv/t-3-07-friluftsloven.md',
    new_related=[
        'pbl-1-8',
        'pbl-19-1',
        'pbl-19-2',
        'spr-strandsonen',
    ],
    new_topics=[
        'strandsone',
        'dispensasjon',
        'medvirkning',
    ],
    new_conclusions=[
        'Friluftsloven klargjør hvilke friluftsinteresser som er verneverdig i strandsonen — '
        'disse hensynene inngår direkte i vurderingen av «nasjonale og regionale interesser» '
        'etter § 19-2 ved dispensasjon i 100-metersbeltet.',
        'Bygging i strandsonen som hindrer allmennhetens ferdsel langs strandlinjen '
        'vil normalt stride mot friluftsloven og vil være et relevant hensyn '
        'mot dispensasjon fra § 1-8.',
        'Kommunen har selvstendig ansvar etter friluftsloven for å sikre allmennhetens '
        'tilgang til sjøen — dette ansvaret supplerer og samvirker med '
        'byggeforbudet i pbl § 1-8.',
    ],
)

print("\nFerdig!")

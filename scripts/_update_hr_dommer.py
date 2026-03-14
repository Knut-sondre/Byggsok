#!/usr/bin/env python3
"""
Oppdaterer frontmatter for 17 Høyesterettsdommer med:
- related: §§ som flertallet ANVENDER i ratio decidendi (ikke bare nevner)
- topics: validerte temaer og begreper fra THEME_REGEX/KNOWN_CONCEPTS
- conclusions: 1-3 presise ratio decidendi-setninger
"""
import yaml
import re
from pathlib import Path

BASE = Path('/home/user/Byggsok')


def update_doc(filepath, new_related, new_topics, new_conclusions):
    path = BASE / filepath
    text = path.read_text(encoding='utf-8')
    if not text.startswith('---'):
        print(f'SKIP (no frontmatter): {filepath}')
        return
    m = re.search(r'^---\s*$', text[3:], re.MULTILINE)
    if not m:
        print(f'SKIP (no end marker): {filepath}')
        return
    fm_end = 3 + m.end()
    fm_raw = text[3:3 + m.start()]
    fm = yaml.safe_load(fm_raw)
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


# =============================================================================
# 1. HR-2010-412-A — Vangen Eiendom — kommunens erstatningsansvar
# Problemstilling: Er kommunen objektivt ansvarlig for ugyldig avslag på
#   bruksendringssøknad etter dagjeldende pbl (1985) § 93 første ledd litra d
#   (tilsvarer pbl 2008 § 20-1)?
# Ratio: Ikke objektivt ansvar. Ansvar forutsetter at kommunens lovforståelse
#   var uforsvarlig på vedtakstidspunktet. Retten anvender erstatningsrettslig
#   culpa-norm, med pbl § 20-1 som rammen for den søknadspliktige handlingen.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2010-412-a.md',
    new_related=[
        'pbl-20-1',   # § om søknadspliktig bruksendring — det vedtaket kommunen avslo
    ],
    new_topics=[
        'saksbehandling',
        'bruksendring',
        'forvaltningsrett',
        'enkeltvedtak',
    ],
    new_conclusions=[
        'Kommunen har ikke objektivt erstatningsansvar for ugyldige forvaltningsvedtak etter plan- og bygningsloven.',
        'Ansvar forutsetter at kommunens lovforståelse på vedtakstidspunktet var uforsvarlig (culpa), ikke bare at vedtaket var ugyldig.',
        'Kommunen ble frifunnet fordi lovforståelsen var forsvarlig da avslagsvedtaket ble fattet, selv om det senere ble kjent ugyldig.',
    ],
)

# =============================================================================
# 2. HR-2015-1092-A — Maria Schultz' gate — krav om detaljregulering
# Problemstilling: Plikter kommunen å kreve detaljregulering for et større
#   boligprosjekt (§ 12-1 tredje ledd), eller kan prosjektet behandles som
#   enkeltsøknad etter § 20-1?
# Ratio: § 12-1 tredje ledd inneholder et objektivt plankrav knyttet til
#   tiltakets art og omfang. Kommunen hadde ingen skjønnsmessig frihet til
#   å unnlate å kreve detaljregulering etter § 12-3.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2015-1092-a.md',
    new_related=[
        'pbl-12-1',   # reguleringsplan — tredje ledd: plankravet
        'pbl-12-3',   # detaljregulering — den plantypen som er obligatorisk
        'pbl-20-1',   # søknadspliktig tiltak — kommunens uriktige behandling
    ],
    new_topics=[
        'plankrav',
        'reguleringsplan',
        'soknadsplikt',
        'rammetillatelse',
    ],
    new_conclusions=[
        'Plankravet i pbl § 12-1 tredje ledd er objektivt: det knytter seg til tiltakets art og omfang, ikke til kommunens skjønnsmessige vurdering.',
        'For «større bygge- og anleggstiltak» som kan få «vesentlige virkninger for miljø og samfunn» er detaljregulering (§ 12-3) obligatorisk — kommunen kan ikke gi rammetillatelse i stedet.',
        'Rammetillatelsen ble opphevet fordi det forelå en materiell planleggingsfeil ved at obligatorisk reguleringsplan ikke ble krevd.',
    ],
)

# =============================================================================
# 3. HR-2016-2229-A — Hol kommune — Sivilombudets rettskildevekt
# Problemstilling: Hvilken rettskildevekt har Sivilombudets uttalelser?
# Ratio: Varierende vekt. Stor vekt dersom forvaltningspraksis har fulgt opp
#   eller lovgiver har gitt tilslutning. Ellers vekt etter overbevisningskraftens
#   kvalitet, sett i sammenheng med øvrig rettskildebilde.
# NB: Saken gjelder dispensasjon (§ 19-2) i Hol — men dommens ratio er
#   rettskildeprinsippet, ikke dispensasjonsvilkårene isolert.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2016-2229-a.md',
    new_related=[
        'pbl-19-2',   # dispensasjon — den materielle bestemmelsen i den konkrete saken
    ],
    new_topics=[
        'saksbehandling',
        'dispensasjon',
        'forvaltningsrett',
    ],
    new_conclusions=[
        'Sivilombudets uttalelser er ikke bindende, men har rettskildevekt som varierer med faktisk etterfølgelse fra forvaltningen og lovgivers tilslutning.',
        'Uten slik etterfølgelse tillegges uttalelsene vekt etter argumentenes overbevisningskraft, sett i sammenheng med det øvrige rettskildebildet.',
        'Prinsippet gjelder generelt for tolkning av plan- og bygningsloven og beslektede lover der Sivilombudet har uttalt seg.',
    ],
)

# =============================================================================
# 4. HR-2017-1834-A — Bori II / Branncelle — ansvarlig utførendes tredjepartsansvar
# Problemstilling: Er ansvarlig utførende erstatningsansvarlig overfor
#   leilighetskjøper (tredjemann) for brudd på branncellekrav i TEK?
# Ratio: Retten anvender pbl § 23-1 (ansvarlig utførendes plikter) som grunnlag.
#   Grov uaktsomhet ved brudd på grunnleggende sikkerhets-/helseforhold gir
#   tredjepartsansvar — presiserer Bori I-terskelen.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2017-1834-a.md',
    new_related=[
        'pbl-23-1',   # ansvarlig utførendes plikter — det primære hjemmelsgrunnlaget
        'pbl-23-4',   # ansvarlig utførendes kontrollansvar — supplerende
    ],
    new_topics=[
        'ansvarsrett',
        'brannsikkerhet',
        'tiltaksklasse',
    ],
    new_conclusions=[
        'Ansvarlig utførende kan holdes erstatningsansvarlig overfor tredjemann (leilighetskjøper) for brudd på branncellekrav etter pbl § 23-1.',
        'Terskelen for tredjepartsansvar er grov uaktsomhet ved brudd på grunnleggende sikkerhets- og helseforhold — noe som ble funnet å foreligge i saken.',
        'Dommen presiserer terskelen fra Bori I: ikke ethvert kontraktsbrudd, men grove pliktbrudd ved fundamentale sikkerhetskrav utløser erstatningsplikt overfor tredjemann.',
    ],
)

# =============================================================================
# 5. HR-2020-1353-A — Grimstad strandsone — straffeutmåling
# Problemstilling: Hva er riktig straffenivå etter forhøyet strafferamme i
#   § 32-9 for ulovlig terrenginngrep og bygging i strandsonen?
# Ratio: Retten anvender § 32-9 (straff) og § 1-8 (strandsoneforbud) direkte.
#   45 dagers ubetinget fengsel. Allmennprevensjon veier tungt ved privatisering
#   av strandsone. Første prinsipielle sak om det forhøyede strafferammepotensial.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2020-1353-a.md',
    new_related=[
        'pbl-1-8',    # forbudet mot tiltak langs sjø — det overtrådte forbudet
        'pbl-32-9',   # straff — den bestemmelsen som utmålingen gjaldt
        'pbl-20-1',   # søknadspliktige tiltak — grunnlag for straffbarheten
    ],
    new_topics=[
        'strandsone',
        'ulovlighetsoppfoelging',
        'terrenginngrep',
    ],
    new_conclusions=[
        'Ulovlig terrenginngrep og oppføring av tennisbane i strandsonen er straffbart etter pbl § 32-9 og ga 45 dagers ubetinget fengsel.',
        'Allmennpreventive hensyn veier tungt ved privatisering av strandsonen — straffenivået skjerpes sammenliknet med praksis under eldre, lavere strafferamme.',
        'Dommen er den første prinsipielle høyesterettsavgjørelsen om straffeutmåling etter den forhøyede strafferammen på 2 år i pbl § 32-9.',
    ],
)

# =============================================================================
# 6. HR-2020-1869-A — Strandsone og kommuneplan — LNF-formål
# Problemstilling: Er kommunens avslag på dispensasjon for naust i strandsonen
#   med LNF-formål i arealdelen gyldig?
# Ratio: Retten anvender § 11-6/§ 11-7 (arealplanens rettsvirkning/formål) og
#   § 19-2 (dispensasjon). Kommuneplanens LNF-formål har selvstendig rettsvirkning.
#   § 1-8 forsterker terskelen for dispensasjon i strandsonen.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2020-1869-a.md',
    new_related=[
        'pbl-11-6',   # rettsvirkning av kommuneplanens arealdel — det rettslige utgangspunktet
        'pbl-11-7',   # arealformål (LNF) — det konkrete formålet som hindret tiltaket
        'pbl-19-2',   # dispensasjonsvedtaket — det retten vurderte
        'pbl-1-8',    # strandsoneforbud — skjerpende kontekst
    ],
    new_topics=[
        'kommuneplan',
        'strandsone',
        'dispensasjon',
        'LNF-omraade',
        'arealformaal',
    ],
    new_conclusions=[
        'Kommuneplanens arealdel med LNF-formål (§ 11-7) har selvstendig rettsvirkning etter § 11-6 og hindrer byggetiltak i strid med planen.',
        'Dispensasjonsvurderingen etter § 19-2 skal være streng i strandsonen, og hensynene bak planen må ikke bli «vesentlig tilsidesatt».',
        'Avslag på dispensasjon for naust i strandsonen ble opprettholdt — strandsonevernet (§ 1-8) og LNF-formålet sammen begrunner en svært høy dispensasjonsterskel.',
    ],
)

# =============================================================================
# 7. HR-2020-312-A — Bori III / Solem — ansvarlig søkers erstatningsansvar
# Problemstilling: Hva er innholdet og rekkevidden av ansvarlig søkers ansvar
#   etter § 23-4, og er alminnelig uaktsomhet tilstrekkelig?
# Ratio: Ansvarlig søker har overordnet koordineringsansvar og selvstendig plikt
#   til å sikre at alle oppgaver er dekket av ansvarsretter. Alminnelig
#   uaktsomhet er tilstrekkelig — grov uaktsomhet er ikke vilkår.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2020-312-a.md',
    new_related=[
        'pbl-23-4',   # ansvarlig søkers plikter — det primære rettsgrunnlaget
        'pbl-23-1',   # ansvarsrettsystemet generelt — supplerende kontekst
    ],
    new_topics=[
        'ansvarsrett',
        'saksbehandling',
        'forvaltningsrett',
    ],
    new_conclusions=[
        'Ansvarlig søker etter pbl § 23-4 har en overordnet kontrollfunksjon og selvstendig ansvar for at alle prosjektoppgaver er dekket av godkjente ansvarsretter.',
        'Brudd på koordineringsplikten er alene tilstrekkelig for erstatningsansvar — alminnelig uaktsomhet er nok, grov uaktsomhet kreves ikke.',
        'Dommen avklarer Bori I-III-serien: ansvarlig søkers ansvar er strengt, men ikke objektivt — culpa er nødvendig og tilstrekkelig terskel.',
    ],
)

# =============================================================================
# 8. HR-2021-1975-A — IKEA Vestby — statlig planbestemmelse og innsigelse
# Problemstilling: Kan statlig planretningslinje/planbestemmelse om
#   kjøpesenterstopp (§ 6-2) danne grunnlag for innsigelse mot reguleringsplan?
# Ratio: Retten anvender § 6-1/§ 6-2 (statlige planretningslinjer/bestemmelser)
#   og § 5-4 (innsigelseskompetanse). Statlige planbestemmelser er bindende for
#   kommunal planlegging og gir lovlig grunnlag for innsigelse.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2021-1975-a.md',
    new_related=[
        'pbl-6-1',    # statlige planretningslinjer — det overordnede grunnlaget
        'pbl-6-2',    # statlige planbestemmelser — kjøpesenterstopp-bestemmelsen
        'pbl-5-4',    # myndigheter med innsigelseskompetanse — virkemiddelet
        'pbl-12-13',  # innsigelse til reguleringsplan og departementets vedtak
    ],
    new_topics=[
        'statlig-planlegging',
        'innsigelse',
        'reguleringsplan',
    ],
    new_conclusions=[
        'Statlige planbestemmelser etter pbl § 6-2 er bindende for kommunal planlegging og gir lovlig grunnlag for innsigelse etter § 5-4.',
        'Kommunen kan ikke vedta reguleringsplan i strid med statlige planbestemmelser — slik plan er ugyldig uten at departementet godkjenner den etter § 12-13.',
        'Dommen avklarer at innsigelsessystemet er det sentrale virkemiddelet for å sikre at nasjonale interesser (her: kjøpesenterstopp) ivaretas i kommunal planlegging.',
    ],
)

# =============================================================================
# 9. HR-2021-2201-A — Bori IV / Kruse Smith — terskel for tredjepartsansvar
# Problemstilling: Medfører brudd på plikter som ansvarlig utførende/søker
#   erstatningsansvar overfor tredjemann (boligkjøper) for utbedringskostnader?
# Ratio: Tredjepartsansvar er en snever sikkerhetsventil. Det kreves grovt
#   pliktbrudd og at tredjemann er påført et betydelig tap. 650 000 kr var
#   utilstrekkelig. Frifinnelse.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2021-2201-a.md',
    new_related=[
        'pbl-23-4',   # ansvarlig utførendes/søkers plikter — grunnlaget for ansvaret
        'pbl-23-1',   # ansvarsrettsystemet — det overordnede systemet
    ],
    new_topics=[
        'ansvarsrett',
        'tiltaksklasse',
    ],
    new_conclusions=[
        'Tredjepartsansvar for ansvarlig utførende/søker etter pbl kap. 23 er en snever sikkerhetsventil som krever grovt pliktbrudd og et betydelig tap for tredjemann.',
        'Utbedringskostnader på ca. 650 000 kr ble ansett som «beskjedne» — vilkårene for tredjepartsansvar var ikke oppfylt.',
        'Dommen avklarer Bori-seriens øvre terskel: ikke alle pliktbrudd i ansvarsrettsystemet medfører ansvar overfor boligkjøpere, bare de mest alvorlige tilfellene.',
    ],
)

# =============================================================================
# 10. HR-2021-2364-A — Utbyggingsavtaler — bristende forutsetninger
# Problemstilling: Er betalingsplikten i utbyggingsavtale ugyldig pga.
#   bristende forutsetninger, og er § 17-3 tredje ledd til hinder for dette?
# Ratio: Retten anvender § 17-3 (utbyggingsavtaler) og ser dette i sammenheng
#   med § 12-7 nr. 10 (rekkefølgebestemmelser). Betalingsplikten var ugyldig
#   pga. bristende forutsetninger uavhengig av § 17-3's spesialregulering.
# NB: Dissens (3-2) — flertallet vant frem med ugyldighetssyndepunktet.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2021-2364-a.md',
    new_related=[
        'pbl-17-3',   # utbyggingsavtalens innhold og begrensninger — den sentrale bestemmelsen
        'pbl-17-1',   # utbyggingsavtaler — hjemmelsparagraf
        'pbl-12-7',   # rekkefølgebestemmelser i reguleringsplan — det bakenforliggende grunnlaget
    ],
    new_topics=[
        'rekkefolgekrav',
        'utbyggingsavtale',
        'reguleringsplan',
        'forvaltningsrett',
    ],
    new_conclusions=[
        'En utbyggingsavtales betalingsplikt kan kjennes ugyldig på avtalerettslig grunnlag (bristende forutsetninger) uavhengig av pbl § 17-3.',
        'Pbl § 17-3 tredje ledd er ikke til hinder for at avtalerettslig ugyldighetslære kommer til anvendelse på utbyggingsavtaler.',
        'Kommunen måtte tilbakebetale kontantbidraget — dissens 3-2, men flertallet fastslo at avtalerettslig kontroll av utbyggingsavtaler er mulig.',
    ],
)

# =============================================================================
# 11. HR-2021-797-A — Overtredelsesgebyr og EMK
# Problemstilling: Er rent objektivt ansvar for overtredelsesgebyr etter
#   § 32-8 femte ledd forenlig med EMK art. 6 (straffebegrepet)?
# Ratio: Retten anvender § 32-8 og EMK art. 6/7. Objektivt ansvar er
#   uforenlig — § 32-8 femte ledd må leses med et krav om alminnelig uaktsomhet.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2021-797-a.md',
    new_related=[
        'pbl-32-8',   # overtredelsesgebyr — den bestemmelsen som ble tolket
        'pbl-32-1',   # kommunens generelle påleggskompetanse — kontekst
    ],
    new_topics=[
        'ulovlighetsoppfoelging',
        'overtredelsesgebyr',
        'forvaltningsrett',
        'enkeltvedtak',
    ],
    new_conclusions=[
        'Overtredelsesgebyr etter pbl § 32-8 er «straff» etter EMK art. 6, og objektivt ansvar er uforenlig med EMKs krav.',
        'Pbl § 32-8 femte ledd må leses med et innfortolket krav om alminnelig uaktsomhet — kommunene kan ikke lenger ilegge gebyr på rent objektivt grunnlag.',
        'Dommen har stor praktisk betydning: alle vedtak om overtredelsesgebyr etter pbl må nå begrunnes med konkrete skyldmomenter.',
    ],
)

# =============================================================================
# 12. HR-2021-953-A — Mortensrud-saken — rekkefølgebestemmelsers grenser
# Problemstilling: Kan kommunen i reguleringsplan fastsette rekkefølgekrav
#   (§ 12-7 nr. 10) som pålegger utbygger å bekoste infrastruktur som ikke
#   utløses eller forsterkes av den aktuelle utbyggingen?
# Ratio: Retten anvender § 12-7 nr. 10 og ser dette i sammenheng med kap. 17.
#   Rekkefølgekravet må dekke reelle behov som utbyggingen faktisk utløser
#   eller forsterker. Dissens 4-1.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2021-953-a.md',
    new_related=[
        'pbl-12-7',   # bestemmelser i reguleringsplan, herunder rekkefølgebestemmelser
        'pbl-12-4',   # rettsvirkning av reguleringsplan — det bindende grunnlaget
        'pbl-17-3',   # utbyggingsavtaler — kontekstuell referanse for proporsjonalitet
    ],
    new_topics=[
        'rekkefolgekrav',
        'reguleringsplan',
        'utbyggingsavtale',
        'infrastruktur-tilknytning',
    ],
    new_conclusions=[
        'Rekkefølgebestemmelser etter pbl § 12-7 nr. 10 kan bare pålegge utbygger å bekoste tiltak som dekker reelle behov utløst eller vesentlig forsterket av den aktuelle utbyggingen.',
        'Påvirkningen mellom utbyggingstiltaket og behovet for infrastruktur må være konkret, reell og signifikant — ikke hypotetisk eller generell.',
        'Adgangen til rekkefølgekrav i § 12-7 nr. 10 begrenses av proporsjonalitetsprinsipper som tilsvarer de som gjelder for utbyggingsavtaler etter kap. 17.',
    ],
)

# =============================================================================
# 13. HR-2022-234-A — Vei i LNF — søknadsplikt og unntak for landbruksvei
# Problemstilling: Gjelder unntaket fra søknadsplikt for landbruksvei i
#   § 20-6 / SAK10 § 4-3 selv om tillatelse ikke er gitt etter landbruksloven?
# Ratio: Retten anvender § 20-6 og SAK10 § 4-3. Unntaket forutsetter at
#   tillatelse faktisk er gitt etter landbrukslovgivningen — det er ikke nok
#   at tiltaket er regulert der. Rivningspålegg etter § 32-3 vurdert.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2022-234-a.md',
    new_related=[
        'pbl-20-6',   # unntak fra søknadsplikt — den bestemmelsen som ble tolket
        'sak10-4-3',  # SAK10 § 4-3: unntak for landbruksvei — presisering
        'pbl-32-3',   # pålegg om retting/riving — ulovlighetsoppfølgingen
    ],
    new_topics=[
        'ulovlighetsoppfoelging',
        'soknadsplikt',
        'unntak-soknadsplikt',
        'LNF-omraade',
    ],
    new_conclusions=[
        'Unntaket fra søknadsplikt for landbruksvei i pbl § 20-6 og SAK10 § 4-3 krever at tillatelse faktisk er gitt etter landbrukslovgivningen.',
        'Det er ikke tilstrekkelig at tiltaket generelt er regulert i annen lovgivning — det er det konkrete samtykket etter sektorlovgivningen som utløser unntaket.',
        'Forholdsmessighetskravet ved ulovlighetsoppfølging (§ 32-3) ble presisert: rivningspålegg må stå i rimelig forhold til overtredelsens alvor og tiltakets art.',
    ],
)

# =============================================================================
# 14. HR-2022-718-A — Tolkning av reguleringsplan — utnyttelsesgrad
# Problemstilling: Hvilken tolkningsmetode skal legges til grunn ved tolkning
#   av reguleringsplanbestemmelser (§ 12-4/§ 12-7), herunder beregning av BYA?
# Ratio: Objektiv tolkning med utgangspunkt i planens ordlyd. Plankart,
#   planbestemmelser og planbeskrivelse ses i sammenheng. Kommunens
#   tolkningspraksis tillegges vekt. Legalitetsprinsippet setter grenser.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2022-718-a.md',
    new_related=[
        'pbl-12-4',   # rettsvirkning av reguleringsplan — det rettslige utgangspunktet
        'pbl-12-7',   # bestemmelser i reguleringsplan — tolkningsobjektet
    ],
    new_topics=[
        'reguleringsplan',
        'grad-av-utnytting',
        'arealformaal',
        'legalitetsprinsippet',
        'bya',
    ],
    new_conclusions=[
        'Reguleringsplanbestemmelser tolkes objektivt med utgangspunkt i planens ordlyd; plankart, planbestemmelser og planbeskrivelse ses i sammenheng.',
        'Ved uklarhet trekkes formålsbetraktninger og reelle hensyn inn, og kommunens konsistente tolkningspraksis tillegges vekt.',
        'Legalitetsprinsippet tilsier at planbestemmelser som begrenser eierrådigheten (herunder utnyttelsesgrad/BYA-beregning) må ha tilstrekkelig klar hjemmel i selve planvedtaket.',
    ],
)

# =============================================================================
# 15. HR-2024-2211-A — Bryggesaken — legalitetsprinsippet og eldre vedtak
# Problemstilling: Var bryggen søknadspliktig etter bygningsloven 1965 § 84,
#   og er rivningspålegget/tvangsmulkten gyldig?
# Ratio: Retten anvender legalitetsprinsippet (Grl. § 113). Bygningsloven 1965
#   § 84 ga ikke klar meldeplikt for enkel trekonstruksjon på betongpåler.
#   Rivningspålegget (pbl § 32-3) og tvangsmulkten (§ 32-5) var ugyldig.
# NB: Saken gjelder primært tolkning av bygningsloven 1965 — men virkning
#   er avgrensing av pbl 2008 §§ 32-3 og 32-5.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2024-2211-a.md',
    new_related=[
        'pbl-32-3',   # pålegg om retting/riving — det vedtaket som ble kjent ugyldig
        'pbl-1-8',    # strandsoneforbud — den materielle konteksten
    ],
    new_topics=[
        'strandsone',
        'ulovlighetsoppfoelging',
        'legalitetsprinsippet',
        'soknadsplikt',
        'tvangsmulkt',
    ],
    new_conclusions=[
        'Legalitetsprinsippet (Grunnloven § 113) krever klar lovhjemmel for inngrep i borgernes rettsstilling, herunder rivningspålegg.',
        'Bygningsloven av 1965 § 84 ga ikke tilstrekkelig klar meldeplikt for en enkel trekonstruksjon (brygge) fundamentert på betongpåler — rivningspålegget etter pbl § 32-3 var ugyldig.',
        'Dommen understreker at myndighetenes ulovlighetsoppfølging forutsetter at tiltaket faktisk var søknadspliktig på det tidspunktet det ble oppført.',
    ],
)

# =============================================================================
# 16. HR-2024-2308-A — Skårersletta — refusjon for infrastruktur
# Problemstilling: Kan kostnadene til infrastruktur økes i et nytt
#   refusjonsvedtak etter at det første vedtaket er opphevet?
# Ratio: Retten anvender §§ 18-6, 18-7 og 18-8 (refusjon). Kostnadene låses
#   i det første vedtaket. Nytt vedtak kan bare korrigere feilene som
#   begrunnet opphevelsen — ikke øke kostnadene.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2024-2308-a.md',
    new_related=[
        'pbl-18-6',   # refusjonsvedtakets innhold — grunnlaget for kostnadsfordelingen
        'pbl-18-7',   # refusjonsberegning — det konkrete beregningsgrunnlaget
        'pbl-18-8',   # fastsettelse av refusjonsbeløp — låsingstidspunktet
    ],
    new_topics=[
        'infrastruktur-tilknytning',
        'refusjon',
        'forvaltningsrett',
        'enkeltvedtak',
    ],
    new_conclusions=[
        'Kostnader til infrastruktur låses i det første refusjonsvedtaket etter pbl kap. 18 og kan ikke økes ved nytt vedtak etter opphevelse.',
        'Nytt refusjonsvedtak kan bare korrigere de feilene som begrunnet opphevelsen av det første vedtaket — ingen annen endring er tillatt.',
        'Dommen sikrer forutsigbarhet for grunneiere: de kan innrette seg etter det første vedtakets kostnadsnivå, selv om vedtaket later oppheves.',
    ],
)

# =============================================================================
# 17. HR-2025-1840-A — Sande-saken — bortfall av byggetillatelse
# Problemstilling: Faller byggetillatelse bort etter § 21-9 der det har vært
#   perioder med svak fremdrift i byggingen?
# Ratio: Retten anvender § 21-9. Bortfall vurderes ut fra sammenhengende
#   toårsperioder — ikke kumulering av perioder med stillstand. Terskelen for
#   hva som regnes som «igangsatt» er lav. Dissens 3-2.
# =============================================================================
update_doc(
    'data/rettspraksis/hr-2025-1840-a.md',
    new_related=[
        'pbl-21-9',   # bortfall av tillatelse — den sentrale bestemmelsen
        'pbl-21-4',   # igangsettingstillatelse — kontekstuell sammenheng
    ],
    new_topics=[
        'bortfall-av-tillatelse',
        'igangsettingstillatelse',
        'byggetillatelse',
    ],
    new_conclusions=[
        'Bortfall av byggetillatelse etter pbl § 21-9 vurderes ut fra om det har gått mer enn to sammenhengende år uten «vesentlig arbeid» — ikke kumulering av kortere stillstandsperioder.',
        'Terskelen for hva som gir et «reelt bidrag til fremdrift» er lav — selv beskjeden byggeaktivitet avbryter fristen etter § 21-9.',
        'Dommen (dissens 3-2) oppfordrer lovgiver til å revidere § 21-9 for å klargjøre kravene til fremdrift, da gjeldende ordlyd gir uheldige insentivstrukturer.',
    ],
)

print("\nFerdig! Alle 17 HR-dommer er oppdatert.")

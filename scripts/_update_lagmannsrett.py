#!/usr/bin/env python3
"""
Oppdaterer frontmatter for lagmannsrettsdommer med presise §-referanser,
temaer og ratio decidendi. Klassifisering gjort med juridisk skjønn.
"""
import yaml
import re
from pathlib import Path

BASE = Path('/home/user/Byggsok')


def update_doc(filepath, new_related, new_topics, new_conclusions):
    path = BASE / filepath
    if not path.exists():
        print(f'MANGLER: {filepath}')
        return
    text = path.read_text(encoding='utf-8')
    if not text.startswith('---'):
        print(f'SKIP (no frontmatter): {filepath}')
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


# =============================================================================
# LA-2019-8060 — Sjøbod i strandsone — presedenseffekt
# Ratio: Retten anvender § 19-2 (dispensasjonsvilkår, interesseavveining) og
# § 1-8 (strandsoneforbudet). Presedensvirkning er et lovfestet moment i
# § 19-2 andre ledd. Statlige planretningslinjer for strandsonen er
# et tolkningselement. Begge §§ er kjernen i avgjørelsen.
# =============================================================================
update_doc(
    'data/rettspraksis/la-2019-8060.md',
    new_related=[
        'pbl-19-2',
        'pbl-1-8',
    ],
    new_topics=[
        'dispensasjon',
        'strandsone',
    ],
    new_conclusions=[
        'Presedensvirkning ved dispensasjon i strandsone er et lovfestet relevant moment etter § 19-2 andre ledd, og er «høyst reell» i pressområder definert av statlige planretningslinjer.',
        'Innvilgelse av dispensasjon kan skape forventninger hos andre grunneiere i området og er dermed en ulempe som veier tungt.',
    ],
)

# =============================================================================
# LA-2022-95573 — Etterhåndsgodkjennelse i strandsone
# Ratio: Retten fastslår prinsippet om at etterhåndssøknader skal behandles
# som om tiltaket ennå ikke er gjennomført — dette er en tolkning av § 19-2
# (dispensasjonsplikten) og § 1-8 (strandsoneforbudet). Retten anvender
# § 19-2 sine interesseavveiningskriterier direkte.
# =============================================================================
update_doc(
    'data/rettspraksis/la-2022-95573.md',
    new_related=[
        'pbl-19-2',
        'pbl-1-8',
    ],
    new_topics=[
        'dispensasjon',
        'strandsone',
        'ulovlighetsoppfoelging',
    ],
    new_conclusions=[
        'Etterhåndsgodkjennelse av tiltak i strandsone skal behandles som om tiltaket ennå ikke er gjennomført — det er ingen «gjort er gjort»-regel.',
        'Ressurs- og miljøbesparelse ved å la et ulovlig tiltak stå er ikke et relevant moment i interesseavveiningen etter § 19-2 andre ledd.',
    ],
)

# =============================================================================
# LB-2004-11610 — Avstandskrav — begrenset domstolsprøving av fritt skjønn
# Ratio: Retten anvender § 29-4 andre ledd (kommunens skjønn ved plassering
# nærmere nabogrense). Fastslår at dette er fritt forvaltningsskjønn —
# bare prøvbart etter myndighetsmisbrukslæren. Saksbehandlingsreglene
# er relevante i klagebehandlingen. Begge § 29-4 og forvaltningsrettslige
# prinsipper er kjernen.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2004-11610.md',
    new_related=[
        'pbl-29-4',
    ],
    new_topics=[
        'avstand-hovedregel',
        'nabosamtykke-plassering',
    ],
    new_conclusions=[
        'Kommunens avgjørelse om å tillate plassering nærmere nabogrense enn 4 meter etter § 29-4 andre ledd er fritt forvaltningsskjønn.',
        'Domstolene kan kun prøve fritt skjønn etter myndighetsmisbrukslæren — ikke overprøve selve vurderingen.',
    ],
)

# =============================================================================
# LB-2009-6346 — Erstatning for manglende kontroll ved brukstillatelse
# Ratio: Kommunens erstatningsansvar for manglende tilsynskontroll ved
# utstedelse av brukstillatelse. Retten anvender tilsynsreglene (nå § 25-1
# og kapittelet om kontroll). Under pbl 1985-regime, men §-referansen er
# nå § 25-1 (tilsyn) og § 32-1 (ulovlighetsoppfølging generelt).
# Også ferdigattest/brukstillatelse — § 21-10.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2009-6346.md',
    new_related=[
        'pbl-25-1',
        'pbl-21-10',
    ],
    new_topics=[
        'ulovlighetsoppfoelging',
        'tilsyn',
        'ferdigattest',
    ],
    new_conclusions=[
        'Kommune er erstatningsansvarlig for tap påført eiere som følge av at det ble utstedt brukstillatelse uten noen form for kontroll/besiktigelse.',
        'Manglende oppfyllelse av tilsynsplikten ved utstedelse av brukstillatelse utgjør ansvarsbetingende uaktsomhet fra kommunen.',
    ],
)

# =============================================================================
# LB-2010-40764 — Bortfall — betydning av manglende underretning
# Ratio: Retten tolker § 21-9 (bortfall av tillatelse) og vurderer om
# manglende underretning etter forvaltningsloven § 27 kan påvirke
# bortfallsvurderingen. § 21-9 er kjernen. Bortfall av tillatelse.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2010-40764.md',
    new_related=[
        'pbl-21-9',
    ],
    new_topics=[
        'bortfall-av-tillatelse',
        'saksbehandling',
        'byggetillatelse',
    ],
    new_conclusions=[
        'Manglende underretning til tiltakshaver etter forvaltningsloven § 27 kan ha betydning for vurderingen av om en byggetillatelse er bortfalt etter § 21-9.',
        'Passivitet hos kommunen med hensyn til underretning kan tale mot at bortfall konstateres, selv om fristen formelt er oversittet.',
    ],
)

# =============================================================================
# LB-2016-76112 — Overtredelsesgebyr opphevet — manglende uaktsomhet
# Ratio: Retten anvender § 32-8 (overtredelsesgebyr) og fastslår at
# skyldkravet (uaktsomhet) ikke var oppfylt. Dette er en sentral tolkning
# av skyldvilkåret i § 32-8. Kan også knyttes til § 32-1 (plikten til å
# følge opp ulovligheter) som bakgrunn, men § 32-8 er hoveddestemmelsen.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2016-76112.md',
    new_related=[
        'pbl-32-8',
    ],
    new_topics=[
        'ulovlighetsoppfoelging',
        'overtredelsesgebyr',
    ],
    new_conclusions=[
        'Overtredelsesgebyr etter § 32-8 forutsetter skyld (uaktsomhet eller forsett) — grunneier er ikke objektivt ansvarlig.',
        'Dersom grunneier ikke hadde kunnskap om det ulovlige forholdet og det ikke foreligger uaktsomhet, skal overtredelsesgebyr oppheves.',
    ],
)

# =============================================================================
# LB-2017-95137 — Reguleringsplan — privat planinitiativ og kommunens rett til å stanse
# Ratio: Retten tolker § 12-11 (privat forslag til reguleringsplan) om
# kommunens rett til å avvise og stanse private planforslag, og § 12-3
# (detaljregulering). Kjernen er kommunens diskresjonære kompetanse.
# § 12-11 er primær, § 12-3 støttende.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2017-95137.md',
    new_related=[
        'pbl-12-11',
        'pbl-12-3',
    ],
    new_topics=[
        'reguleringsplan',
        'plankrav',
        'saksbehandling',
    ],
    new_conclusions=[
        'Kommunen har vid adgang til å avvise eller stanse private planforslag etter § 12-11 andre ledd — forslagsstilleren har intet rettskrav på at planen vedtas.',
        'Kommunen kan avvise et privat planforslag dersom det strider mot overordnede planer eller kommunens egne planleggingsstrategier.',
    ],
)

# =============================================================================
# LB-2019-183702 — Presedens som relevant ulempe ved dispensasjon
# Ratio: Retten tolker § 19-2 andre ledd andre punktum — interesseavveiningen.
# Fastslår at «presedens for senere saker» er en relevant ulempe å vekte.
# § 19-2 er eneste kjerne.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2019-183702.md',
    new_related=[
        'pbl-19-2',
    ],
    new_topics=[
        'dispensasjon',
    ],
    new_conclusions=[
        'Eventuell presedens for senere dispensasjonssaker er en relevant ulempe i interesseavveiningen etter § 19-2 andre ledd andre punktum.',
        'Retten kan legge vekt på at en dispensasjon vil skape forventninger og press om likebehandling i tilsvarende saker.',
    ],
)

# =============================================================================
# LB-2019-43891 — Hensynssone i kommuneplan — rekkevidden av § 11-8
# Ratio: Retten anvender § 11-8 (hensynssoner) og § 11-9 (generelle
# bestemmelser til kommuneplanens arealdel). § 11-6 (rettsvirkning) er
# bakenforliggende premiss. Retten fastslår at hensynssoner krever
# utfyllende bestemmelser for full rettsvirkning.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2019-43891.md',
    new_related=[
        'pbl-11-8',
        'pbl-11-9',
        'pbl-11-6',
    ],
    new_topics=[
        'kommuneplan',
        'hensynssone',
        'saksbehandling',
    ],
    new_conclusions=[
        'Hensynssoner etter § 11-8 har selvstendig rettsvirkning og kan gi grunnlag for avslag på byggesøknad.',
        'Hensynssonens innhold og begrensninger må fremgå klart av planbestemmelsene — § 11-9 krever utfyllende bestemmelser for at hensynssonen skal ha full rettsvirkning.',
    ],
)

# =============================================================================
# LB-2020-19894 — Drammensveien 41 — hovedombygging vs. rehabilitering
# Ratio: Retten tolker § 31-2 (krav ved tiltak på eksisterende byggverk)
# og definitionen av «hovedombygging». § 20-1 (søknadsplikt for tiltak) er
# relevant fordi tiltaksklassifiseringen avgjør hvilke krav som gjelder.
# Relevanskravet for tekniske krav er kjernen.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2020-19894.md',
    new_related=[
        'pbl-31-2',
        'pbl-20-1',
    ],
    new_topics=[
        'eksisterende-byggverk',
        'hovedombygging',
        'bruksendring',
    ],
    new_conclusions=[
        'Vurderingen av om tiltak på eksisterende byggverk er «hovedombygging» etter § 31-2 er rettsanvendelsesskjønn som domstolene kan prøve fullt ut.',
        'Relevanskravet innebærer at det må være sammenheng mellom det omsøkte tiltaket og kravet som påberopes — det er ikke nødvendig at det gjøres fysisk inngrep i det elementet kravet gjelder.',
    ],
)

# =============================================================================
# LB-2022-20040 — Overtredelse av mindre betydning
# Ratio: Retten tolker § 32-1 andre ledd — unntaket for «overtredelse av
# mindre betydning». Dette er direkte tolkning av kriteriene for når
# ulovlighetsoppfølging kan unnlates.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2022-20040.md',
    new_related=[
        'pbl-32-1',
    ],
    new_topics=[
        'ulovlighetsoppfoelging',
    ],
    new_conclusions=[
        'Unntaket for «overtredelse av mindre betydning» i § 32-1 andre ledd beror på en helhetsvurdering av overtredelsens omfang, varighet, skadevirkninger og tilsigtede formål.',
        'Selv om en overtredelse er gammel og tilsynelatende mindre alvorlig, kan kommunen ha plikt til å forfølge den dersom den er av reell betydning.',
    ],
)

# =============================================================================
# LB-2024-8424 — Brygge i Bærum — dispensasjon i nedbygget strandsone
# Ratio: Retten tolker § 19-2 (dispensasjonsvilkår) og § 1-8 (strandsone-
# forbud). Kjernen er at graden av allerede eksisterende nedbygging i
# strøket er et relevant moment i fordelsvurderingen. Kontroversielt.
# =============================================================================
update_doc(
    'data/rettspraksis/lb-2024-8424.md',
    new_related=[
        'pbl-19-2',
        'pbl-1-8',
    ],
    new_topics=[
        'dispensasjon',
        'strandsone',
    ],
    new_conclusions=[
        'I allerede sterkt nedbyggede og privatiserte strandsoneområder kan fordelene ved dispensasjon være relativt sett større, slik at vilkårene i § 19-2 lettere kan oppfylles.',
        'Statsforvalterens avslag ble kjent ugyldig fordi det bygget på uriktig rettsanvendelse — graden av eksisterende nedbygging ble ikke tilstrekkelig vektet.',
        'Dommen er kontroversiell og kritisert for å tilsynelatende senke dispensasjonsterskelen i strandsonen i strid med forarbeidene.',
    ],
)

# =============================================================================
# LE-2010-201599 — Avstandskrav nabogrense — fritt skjønn
# Ratio: Bekrefter LB-2004-11610. Kommunens avgjørelse om avstand etter
# § 29-4 er fritt forvaltningsskjønn med begrenset domstolsprøving.
# =============================================================================
update_doc(
    'data/rettspraksis/le-2010-201599.md',
    new_related=[
        'pbl-29-4',
    ],
    new_topics=[
        'avstand-hovedregel',
        'nabosamtykke-plassering',
    ],
    new_conclusions=[
        'Kommunens avgjørelse om avstandskrav etter § 29-4 er fritt forvaltningsskjønn — domstolene kan ikke overprøve selve vurderingen, kun myndighetsmisbruk.',
        'Bekrefter prinsippet fra LB-2004-11610 om begrenset domstolsprøving ved plassering nærmere nabogrense enn lovens hovedregel.',
    ],
)

# =============================================================================
# LE-2015-186577 — Veranda på støttemur — nytt tiltak etter § 29-4
# Ratio: Retten anvender § 29-4 andre ledd og fastslår at en veranda
# oppå en godkjent støttemur er et selvstendig nytt tiltak som krever
# egen vurdering av avstandskravet. Tiltaksbegrepet er sentralt.
# =============================================================================
update_doc(
    'data/rettspraksis/le-2015-186577.md',
    new_related=[
        'pbl-29-4',
        'pbl-20-1',
    ],
    new_topics=[
        'avstand-hovedregel',
        'tiltaksbegrep',
        'nabosamtykke-plassering',
    ],
    new_conclusions=[
        'En veranda etablert oppå en godkjent støttemur er et selvstendig nytt tiltak som krever egen vurdering etter § 29-4 andre ledd.',
        'Det er uten betydning at verandaen ikke er nærmere naboeiendommen enn den allerede godkjente støttemuren — hvert tiltak vurderes selvstendig.',
    ],
)

# =============================================================================
# LF-2012-071027 — Plassering av byggverk — fritt skjønn etter § 29-4
# Ratio: Retten tolker § 29-4 om kommunens frie skjønn ved plassering.
# Fastslår at domstolsprøvingen begrenses til myndighetsmisbrukslæren.
# Avveiningen mellom nabointeresser og tiltakshavers interesser.
# =============================================================================
update_doc(
    'data/rettspraksis/lf-2012-071027.md',
    new_related=[
        'pbl-29-4',
    ],
    new_topics=[
        'avstand-hovedregel',
        'nabosamtykke-plassering',
    ],
    new_conclusions=[
        'Kommunens avgjørelse om å tillate plassering nærmere nabogrense enn § 29-4 sin hovedregel er fritt forvaltningsskjønn.',
        'Domstolene kan kun prøve om kommunen har holdt seg innenfor myndighetsmisbrukslærens rammer — ikke overprøve avveiningen mellom nabointeresser og tiltakshavers behov.',
    ],
)

# =============================================================================
# LF-2024-88140 — Ulovlig utleie — straff for bruksendring uten søknad
# Ratio: Retten anvender § 20-1 bokstav d (bruksendring som søknadspliktig
# tiltak) og § 32-9 (straff). Lagmannsretten fastlegger straffutmålings-
# momenter. § 20-1 definerer den straffbare handlingen, § 32-9 er
# straffehjemmelen.
# =============================================================================
update_doc(
    'data/rettspraksis/lf-2024-88140.md',
    new_related=[
        'pbl-20-1',
        'pbl-32-9',
    ],
    new_topics=[
        'bruksendring',
        'ulovlighetsoppfoelging',
        'soknadsplikt',
    ],
    new_conclusions=[
        'Utleie av næringslokaler til boligformål uten bruksendringstillatelse er straffbart etter § 20-1 jf. § 32-9.',
        'Lagmannsretten fastsatte bot kr 35 000 for ulovlig utleie over 5 år og fastlegger at varighet, omfang og graden av vinning er sentrale straffutmålingsmomenter.',
    ],
)

# =============================================================================
# LG-2019-140082 — Medvirkning — mangelfull varsling ved reguleringsendring
# Ratio: Retten anvender § 5-2 (høring og offentlig ettersyn), § 12-10
# (behandling av reguleringsplanforslag) og § 12-14 (endring av plan).
# Saksbehandlingsfeilen gjør planvedtaket ugyldig — vesentlig endring
# etter høring krever ny varsel og nytt ettersyn.
# =============================================================================
update_doc(
    'data/rettspraksis/lg-2019-140082.md',
    new_related=[
        'pbl-5-2',
        'pbl-12-10',
        'pbl-12-14',
    ],
    new_topics=[
        'medvirkning',
        'reguleringsplan',
        'saksbehandling',
    ],
    new_conclusions=[
        'Vesentlige endringer i reguleringsplanforslag etter offentlig ettersyn krever ny varsling og nytt offentlig ettersyn etter § 12-10 jf. § 5-2.',
        'Saksbehandlingsfeil som innebærer at berørte parter ikke fikk anledning til å uttale seg om vesentlige planendringer, er ugyldiggjørende for planvedtaket.',
    ],
)

# =============================================================================
# LG-2020-29681 — Bortfall — suspensjon av frist ved forhold utenfor kontroll
# Ratio: Retten tolker § 21-9 (bortfall av tillatelse). Fastslår at
# ekstraordinære forhold utenfor tiltakshavers kontroll kan suspendere
# bortfallsfristen. Dette er en viktig presisering av § 21-9.
# =============================================================================
update_doc(
    'data/rettspraksis/lg-2020-29681.md',
    new_related=[
        'pbl-21-9',
    ],
    new_topics=[
        'bortfall-av-tillatelse',
        'rammetillatelse',
    ],
    new_conclusions=[
        'Forhold utenfor tiltakshavers kontroll — force majeure-lignende situasjoner — kan suspendere bortfallsfristen i § 21-9.',
        'En rammetillatelse er ikke bortfalt dersom manglende oppstart skyldes hindringer som tiltakshaver ikke råder over og ikke kan forventes å overvinne.',
    ],
)

# =============================================================================
# LG-2023-37886 — Parkering «bestemt i plan» — avstandskrav i nabogrense
# Ratio: Retten tolker § 29-4 første ledd om unntak for tiltak som er
# «bestemt i plan». Fastslår at inntegning av parkeringsplass i
# reguleringsplankartet er tilstrekkelig — selv om det er i strid med
# byggegrenselinjen. Plankartet er juridisk bindende arealangivelse.
# =============================================================================
update_doc(
    'data/rettspraksis/lg-2023-37886.md',
    new_related=[
        'pbl-29-4',
        'pbl-12-4',
    ],
    new_topics=[
        'avstand-hovedregel',
        'reguleringsplan',
        'parkering',
    ],
    new_conclusions=[
        'Inntegning av parkeringsplass i nabogrense i reguleringsplankartet er tilstrekkelig til at tiltaket er «bestemt i plan» etter § 29-4 første ledd, slik at avstandskravet ikke gjelder.',
        'Plankartet er juridisk bindende — en slik inntegning er et planvedtak som avgjør retten til å bygge i nabogrense, selv om inntegningen er i strid med en byggegrensemarkering i samme kart.',
    ],
)

print('\nFerdig!')

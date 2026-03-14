#!/usr/bin/env python3
"""Oppdater frontmatter for forarbeider basert på LLM-klassifisering."""
import yaml
import re
import sys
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
        print(f'SKIP (no frontmatter end): {filepath}')
        return
    fm_end = 3 + m.end()
    fm = yaml.safe_load(text[3:3 + m.start()])
    body = text[fm_end:]

    fm['related'] = new_related
    fm['topics'] = new_topics
    if new_conclusions:
        fm['conclusions'] = new_conclusions

    new_fm = yaml.dump(fm, allow_unicode=True, default_flow_style=False,
                       sort_keys=False, width=120)
    path.write_text(f'---\n{new_fm}---\n{body}', encoding='utf-8')
    print(f'OK: {Path(filepath).name} '
          f'({len(new_related)} related, {len(new_topics)} topics, '
          f'{len(new_conclusions)} conclusions)')


# ============================================================
# 1. ot-prp-32-2007-2008-dispensasjon
#    Forarbeidene til pbl. kap. 19 (§§ 19-1 til 19-4).
#    Drøfter vilkårene i § 19-2 inngående (to kumulative vilkår,
#    rettsanvendelses- vs. fritt skjønn, «kan»-skjønnet, personlige
#    hensyn, forholdet til § 1-8 og § 1-1, dispensasjon fra planer).
#    Bevarer kryss-doc-ref: prop-169-l-2020-2021, kdd-2024-dispensasjon-relevante-fordeler
# ============================================================
update_doc(
    'data/forarbeider/ot-prp-32-2007-2008-dispensasjon.md',
    new_related=[
        'pbl-19-1',
        'pbl-19-2',
        'pbl-19-3',
        'pbl-19-4',
        'pbl-1-1',
        'pbl-1-8',
        'prop-169-l-2020-2021',
        'kdd-2024-dispensasjon-relevante-fordeler',
    ],
    new_topics=[
        'dispensasjon',
        'fordel-ulempe-vurdering',
        'strandsone',
        'plankrav',
        'saksbehandling',
    ],
    new_conclusions=[
        ('Dispensasjonsvilkårene i § 19-2 andre ledd er rettsanvendelsesskjønn som '
         'kan prøves fullt ut av domstolene — en bevisst endring fra Rt. 2007 s. 257 '
         '(Trallfa-dommen) der hele § 7-vurderingen ble ansett som fritt skjønn.'),
        ('Terskelen heves fra alminnelig interesseovervekt (gammel § 7) til kvalifisert '
         'interesseovervekt: fordelene må være «klart» større enn ulempene. En marginal '
         'fordelsovervekt er ikke tilstrekkelig.'),
        ('Personlige hensyn (økonomi, helse, familie) er normalt irrelevante i '
         'dispensasjonsvurderingen; kun «helt spesielle sosialmedisinske» hensyn kan '
         'unntaksvis tillegges vekt.'),
        ('Hensynene bak bestemmelsen det dispenseres fra — og hensynene i § 1-1 — '
         'utgjør en absolutt skranke: de kan ikke bli «vesentlig tilsidesatt». '
         'Vurderingen forutsetter konkret identifikasjon av hvilke hensyn som bærer.'),
        ('Selv om vilkårene er oppfylt har kommunen et fritt «kan»-skjønn om '
         'dispensasjon bør gis; dette skjønnet er kun begrenset av de alminnelige '
         'forvaltningsrettslige krav til saklighet og forsvarlighet.'),
    ],
)

# ============================================================
# 2. ot-prp-45-2007-2008
#    Hovedproposisjonen for byggesaksdelen (pbl. del 4, kap. 20-32).
#    Drøfter §§ 20-1, 20-5, 21-7, 22-1–23-2, 27-1, 27-2, 27-4,
#    29-4, 31-2, 32-1, 32-3, 32-8 inngående.
#    SAK10 § 4-1 nevnes som delegasjonshjemmel.
#    Bevarer kryss-doc-ref: ot-prp-32-2007-2008-dispensasjon
# ============================================================
update_doc(
    'data/forarbeider/ot-prp-45-2007-2008.md',
    new_related=[
        'pbl-20-1',
        'pbl-20-5',
        'pbl-21-7',
        'pbl-22-1',
        'pbl-22-2',
        'pbl-23-1',
        'pbl-23-2',
        'pbl-24-1',
        'pbl-27-1',
        'pbl-27-2',
        'pbl-27-4',
        'pbl-29-4',
        'pbl-31-2',
        'pbl-32-1',
        'pbl-32-3',
        'pbl-32-8',
        'sak10-4-1',
        'ot-prp-32-2007-2008-dispensasjon',
    ],
    new_topics=[
        'soknadsplikt',
        'unntak-soknadsplikt',
        'avstand-hovedregel',
        'frittliggende-smaabygg',
        'ansvarsrett',
        'tiltaksklasse',
        'saksbehandling',
        'ulovlighetsoppfoelging',
        'infrastruktur-tilknytning',
        'eksisterende-byggverk',
        'nabovarsling',
    ],
    new_conclusions=[
        ('§ 20-1 gir en uttømmende liste over søknadspliktige tiltak; terskelen er '
         'knyttet til konsekvensene for omgivelsene og evnen til å oppfylle tekniske krav, '
         'ikke til tiltakets formål.'),
        ('§ 20-5 og SAK10 § 4-1 fritar mindre tiltak fra søknadsplikt, men de '
         'materielle lovkravene (plan, avstand, TEK) gjelder fullt ut; '
         'tiltakshaver bærer risikoen for lovligheten.'),
        ('§ 29-4 viderefører 4-meters avstandsregel fra nabogrense; '
         'frittliggende småbygg (garasje/uthus) med mønehøyde ≤ 4 m og gesims ≤ 3 m '
         'kan plasseres inntil 1 m fra grensen uten nabosamtykke.'),
        ('§ 32-1 innfører en lovfestet plikt (ikke bare adgang) for kommunen til å '
         'forfølge ulovlige forhold; plikten gjelder ikke bagatellmessige overtredelser.'),
        ('Saksbehandlingsfristen på 3 uker (§ 21-7) gjelder kun for søknader i '
         'samsvar med plan, uten dispensasjon, uten nabomerknader og uten behov '
         'for uttalelse fra annen myndighet; ved fristoverskridelse gis gebyrreduksjon, '
         'ikke automatisk tillatelse.'),
    ],
)

# ============================================================
# 3. prop-110-l-2016-2017
#    Endringer i pbl.: viktigst for byggesak er ny § 19-2 fjerde ledd
#    om vilkårsbruk ved dispensasjon; også endringer i kap. 12
#    (rekkefølgebestemmelser, oppstartsmøte).
#    Bevarer kryss-doc-refs: ot-prp-32-2007-2008-dispensasjon, prop-169-l-2020-2021
# ============================================================
update_doc(
    'data/forarbeider/prop-110-l-2016-2017.md',
    new_related=[
        'pbl-19-2',
        'pbl-12-7',
        'pbl-12-8',
        'pbl-12-10',
        'ot-prp-32-2007-2008-dispensasjon',
        'prop-169-l-2020-2021',
    ],
    new_topics=[
        'dispensasjon',
        'reguleringsplan',
        'rekkefolgekrav',
        'saksbehandling',
    ],
    new_conclusions=[
        ('Prop. 110 L innfører plikt for kommunen til å vurdere vilkårsbruk ved '
         'dispensasjon (§ 19-2 fjerde ledd, nå opphevet). Vilkår må ha saklig '
         'sammenheng med dispensasjonens formål og ikke være uforholdsmessig '
         'tyngende.'),
        ('Vilkårsbruk kan gjøre dispensasjon forsvarlig i tilfeller der '
         'ubetinget dispensasjon ellers ville vært tvilsomt — kommunen skal '
         'vurdere mellomløsninger fremfor «alt-eller-ingenting»-praksis.'),
        ('Rekkefølgebestemmelser i reguleringsplan (§ 12-7 nr. 10) er et sentralt '
         'virkemiddel for å sikre infrastruktur i rett tid; for vide eller '
         'upresise krav kan imidlertid forsinke boligbygging unødvendig.'),
    ],
)

# ============================================================
# 4. prop-122-l-2009-2010
#    Justeringsproposisjon rett før ikrafttredelse 1. juli 2010.
#    Drøfter kap. 22 (sentral godkjenning), kap. 23 (lokal godkjenning),
#    kap. 24 (uavhengig kontroll), tiltaksklasser (§ 22-2/23-1),
#    ferdigattest/midlertidig brukstillatelse (§§ 21-10/21-11).
#    Bevarer kryss-doc-ref: ot-prp-45-2007-2008
# ============================================================
update_doc(
    'data/forarbeider/prop-122-l-2009-2010.md',
    new_related=[
        'pbl-22-1',
        'pbl-22-2',
        'pbl-22-3',
        'pbl-23-1',
        'pbl-23-2',
        'pbl-24-1',
        'pbl-24-2',
        'pbl-21-4',
        'sak10-2-1',
        'ot-prp-45-2007-2008',
    ],
    new_topics=[
        'ansvarsrett',
        'tiltaksklasse',
        'ferdigattest',
        'midlertidig-brukstillatelse',
        'tilsyn',
        'kontroll',
    ],
    new_conclusions=[
        ('Sentral godkjenning er frivillig og gir kun en presumsjon for at '
         'kvalifikasjonskravene er oppfylt; kommunen kan fortsatt kontrollere '
         'kvalifikasjonene i tilsynet uavhengig av godkjenningsstatus.'),
        ('Uavhengig kontroll er obligatorisk for fuktsikring (tiltaksklasse 1), '
         'bygningsfysikk (tiltaksklasse 1), konstruksjonssikkerhet, geoteknikk '
         'og brannsikkerhet (tiltaksklasse 2-3); kontrollen forutsetter '
         'organisatorisk og økonomisk uavhengighet fra det kontrollerte foretaket.'),
        ('Tiltaksklasse-inndelingen (1-3) er den sentrale differensieringsmekanismen '
         'for krav til kvalifikasjoner og kontroll — inndelingen baserer seg på '
         'tiltakets kompleksitet, vanskelighetsgrad og konsekvenser av feil.'),
    ],
)

# ============================================================
# 5. prop-169-l-2020-2021
#    Endringer i § 19-2: (a) «etter en samlet vurdering» fjernes fra
#    andre ledd, (b) fjerde ledd oppheves, (c) nasjonale/regionale
#    interesser tilføyes i første ledd. Drøfter § 19-2 nøye.
#    Bevarer kryss-doc-refs: ot-prp-32-2007-2008-dispensasjon, kdd-2025-dispensasjon-samlet-enkeltvis
# ============================================================
update_doc(
    'data/forarbeider/prop-169-l-2020-2021.md',
    new_related=[
        'pbl-19-2',
        'pbl-19-1',
        'pbl-1-1',
        'pbl-1-8',
        'ot-prp-32-2007-2008-dispensasjon',
        'kdd-2025-dispensasjon-samlet-enkeltvis',
    ],
    new_topics=[
        'dispensasjon',
        'strandsone',
        'saksbehandling',
        'fordel-ulempe-vurdering',
    ],
    new_conclusions=[
        ('Fjerningen av «etter en samlet vurdering» fra § 19-2 andre ledd er '
         'ikke ment å endre den materielle dispensasjonsterskelen; '
         '«klart større»-kravet (kvalifisert interesseovervekt) videreføres uendret.'),
        ('Nasjonale og regionale interesser er nå en eksplisitt del av den '
         'absolutte skranken i § 19-2 første ledd — dette er ment å kompensere '
         'for opphevelsen av fjerde ledd og innebærer ingen materiell endring av '
         'gjeldende rett.'),
        ('Forslaget om å fjerne ordet «klart» for å senke terskelen fra '
         'kvalifisert til alminnelig interesseovervekt ble forkastet av '
         'Stortinget — innstrammingen fra 2008 videreføres.'),
        ('Relevante fordeler er fortsatt begrenset til areal- og '
         'ressursdisponeringshensyn; personlige hensyn tillegges kun vekt '
         'unntaksvis ved «helt spesielle sosialmedisinske» omstendigheter.'),
    ],
)

# ============================================================
# 6. prop-64-l-2020-2021
#    Revisjon av § 31-2 og innføring av ny § 31-4 om unntak fra
#    tekniske krav for eksisterende byggverk. Introduserer «relevante
#    krav» og forholdsmessighetsvurdering. Regulerer oppdeling til hybler.
#    Bevarer kryss-doc-ref: ot-prp-45-2007-2008
# ============================================================
update_doc(
    'data/forarbeider/prop-64-l-2020-2021.md',
    new_related=[
        'pbl-31-2',
        'pbl-31-4',
        'pbl-20-1',
        'pbl-19-2',
        'ot-prp-45-2007-2008',
    ],
    new_topics=[
        'eksisterende-byggverk',
        'bruksendring',
        'universell-utforming',
        'oppdeling-boenhet',
        'overgangsbestemmelser',
    ],
    new_conclusions=[
        ('§ 31-2 innfører «relevante krav» som ny hovedregel: kun tekniske krav '
         'med naturlig sammenheng med det konkrete tiltaket kan kreves oppfylt — '
         'en fasadeendring utløser ikke lenger krav til parkering eller '
         'uteoppholdsareal.'),
        ('Forholdsmessighetsvurderingen i § 31-2 innebærer at kommunen ikke '
         'kan kreve oppfyllelse av krav som er uforholdsmessige sett hen til '
         'tiltakets art/omfang, kostnader, byggverkets alder og oppnådd nytte.'),
        ('§ 31-4 er en selvstendig unntakshjemmel for tekniske krav (TEK) i '
         'eksisterende byggverk — terskelen er lavere enn for dispensasjon '
         'etter § 19-2, fordi vurderingen er om unntak er «forsvarlig» '
         'ut fra sikkerhet, helse og miljø.'),
        ('Oppdeling av boenhet til hybler er gjort søknadspliktig; kommunen kan '
         'fastsette bestemmelser om hyblifisering i arealplan.'),
    ],
)

# ============================================================
# 7. prop-99-l-2013-2014
#    Forenklinger: utvidet unntak fra søknadsplikt (§ 20-5 + SAK10 § 4-1)
#    for frittliggende bygning ≤50 m², tilbygg ≤15 m², terrasse, levegg,
#    støttemur. Oppheving av lokal godkjenning (kap. 22). Nabovarsling.
#    Bevarer kryss-doc-ref: ot-prp-45-2007-2008
# ============================================================
update_doc(
    'data/forarbeider/prop-99-l-2013-2014.md',
    new_related=[
        'pbl-20-5',
        'pbl-20-1',
        'pbl-22-1',
        'pbl-29-4',
        'pbl-21-7',
        'sak10-4-1',
        'ot-prp-45-2007-2008',
    ],
    new_topics=[
        'soknadsplikt',
        'unntak-soknadsplikt',
        'frittliggende-smaabygg',
        'ansvarsrett',
        'nabovarsling',
        'avstand-hovedregel',
        'saksbehandling',
    ],
    new_conclusions=[
        ('§ 20-5 og SAK10 § 4-1 gir søknadsfritak for frittliggende bygning ≤50 m² '
         '(mønehøyde ≤4 m, gesims ≤3 m, ikke beboelse) som kan plasseres inntil '
         '1 m fra nabogrense — søknadsfritaket fritar ikke fra lovens materielle krav.'),
        ('Tilbygg ≤15 m² uten rom for varig opphold er unntatt søknadsplikt '
         'forutsatt samsvar med plan og overholdelse av avstandskravene etter § 29-4.'),
        ('Ordningen med lokal godkjenning oppheves; foretak uten sentral godkjenning '
         'kan påta seg ansvar ved egenerklæring direkte overfor kommunen.'),
        ('Tiltakshaver bærer fullt ansvar for lovligheten av søknadsfrie tiltak '
         '— plan, avstand og tekniske krav (TEK) gjelder uavkortet.'),
    ],
)

print("\nFerdig!")

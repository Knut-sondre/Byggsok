#!/usr/bin/env python3
"""
Oppdaterer frontmatter for 18 Rt-avgjørelser med:
- related: §§ Høyesterett ANVENDER (mappet fra pbl 1985 til pbl 2008)
- topics: validerte temaer og begreper
- conclusions: ratio decidendi (1-3 setninger)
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
    new_fm = yaml.dump(fm, allow_unicode=True, default_flow_style=False,
                       sort_keys=False, width=120)
    path.write_text(f'---\n{new_fm}---\n{body}', encoding='utf-8')
    print(f'OK: {Path(filepath).name} ({len(new_related)} related, {len(new_topics)} topics)')


# ==============================================================================
# Rt-1983-1067 — Bruksendring, definisjon
# Pbl 1985 § 93 (søknadsplikt/bruksendring) = pbl 2008 § 20-1
# Ratio: Grensen for søknadspliktig bruksendring trekkes ut fra bygningslovens formål —
# avgjørende er om forandringen er av karakter og betydning for de formål loven skal tjene.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-1983-1067.md',
    new_related=['pbl-20-1'],
    new_topics=['bruksendring', 'soknadsplikt', 'tiltaksbegrep'],
    new_conclusions=[
        'Det skal ikke trekkes vide grenser for adgangen til uten tillatelse å foreta bruksendringer; '
        'avgjørende er om forandringen av virksomhetens karakter er av betydning ut fra de formål '
        'bygningsloven skal tjene.',
        'Retten til bruksendring uten søknad (pbl § 20-1) er snevrere enn tidligere antatt — '
        'bygningsmyndighetenes vurdering av om ny bruk utløser søknadsplikt skal ta utgangspunkt '
        'i lovens formål, ikke bare den fysiske endringen.',
    ],
)

# ==============================================================================
# Rt-1993-278 — Kommuneplanens rettsvirkning
# Pbl 1985 §§ om kommuneplan = pbl 2008 § 11-6 (rettsvirkning)
# Ratio: Kommuneplanens arealdel er rettslig bindende; tiltak i strid med planen
# krever dispensasjon.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-1993-278.md',
    new_related=['pbl-11-6', 'pbl-11-7', 'pbl-19-2'],
    new_topics=['kommuneplan', 'plankrav', 'dispensasjon', 'arealformaal'],
    new_conclusions=[
        'Kommuneplanens arealdel har bindende rettsvirkning for arealbruken (§ 11-6), '
        'og tiltak i strid med planen krever dispensasjon etter § 19-2.',
        'Dommen avklarte at kommuneplanen ikke bare er et styringssignal, men et rettslig '
        'bindende dokument — prinsippet som er videreført i pbl 2008 § 11-6.',
    ],
)

# ==============================================================================
# Rt-1998-416 — Jordsameiedommen, reguleringsplan og erstatning
# Pbl 1985 §§ 31 ff. (reguleringsplan), § 42 (innløsning) = pbl 2008 §§ 12-4, 12-5, 15-2
# Ratio: Reguleringsplan gir normalt ikke grunnlag for erstatning (alminnelig reguleringsrisiko).
# Erstatning krever innløsning (§ 15-2) eller ekspropriasjon (Grl § 105).
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-1998-416.md',
    new_related=['pbl-12-4', 'pbl-12-5', 'pbl-15-2'],
    new_topics=['reguleringsplan', 'innlosning', 'arealformaal'],
    new_conclusions=[
        'Reguleringsplan som innskrenker grunneierens rådighet gir som hovedregel ikke '
        'krav på erstatning — dette utgjør alminnelig reguleringsrisiko (§ 12-4).',
        'Erstatning forutsetter enten innløsning etter § 15-2 dersom eiendommen ikke '
        'kan nyttes på regningssvarende måte, eller at inngrepet er så kvalifisert at '
        'det utgjør ekspropriasjon etter Grunnloven § 105.',
        'Dissens 3-2. Dommen er grunnleggende for forståelsen av grensen mellom '
        'erstatningsfri regulering og erstatningspliktig ekspropriasjon i plansaker.',
    ],
)

# ==============================================================================
# Rt-2000-1066 — Skotta-dommen, plankrav for større tiltak
# Pbl 1985 § 23 (reguleringsplanplikt) = pbl 2008 § 12-1 tredje ledd
# Ratio: Kommunen kan kreve reguleringsplan for vesentlige endringer i arealbruken
# selv om tiltaket ikke strider mot kommuneplanen.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2000-1066.md',
    new_related=['pbl-12-1', 'pbl-12-3', 'pbl-11-6'],
    new_topics=['plankrav', 'reguleringsplan', 'medvirkning'],
    new_conclusions=[
        'Kommunen kan stille krav om reguleringsplan for «større bygge- og anleggstiltak» '
        'etter § 12-1 tredje ledd, selv om tiltaket ikke er i strid med kommuneplanen.',
        'Plankravet er begrunnet i reguleringsplanprosessens rettssikkerhetsgarantier: '
        'nabomedvirkning og helhetlig vurdering av konsekvenser.',
    ],
)

# ==============================================================================
# Rt-2002-209 — Sæther-dommen, forholdsmessighet ved ulovlighetsoppfølging
# Pbl 1985 §§ om pålegg og sanksjoner = pbl 2008 § 32-3
# Ratio: Ulovlighetsoppfølging er underlagt strengere forholdsmessighetskrav enn
# alminnelig myndighetsmisbrukslære.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2002-209.md',
    new_related=['pbl-32-3', 'pbl-32-1'],
    new_topics=['ulovlighetsoppfoelging', 'saksbehandling'],
    new_conclusions=[
        'Sanksjoner ved ulovlighetsoppfølging etter § 32-3 er underlagt et '
        'forholdsmessighetskrav som er strengere enn den alminnelige myndighetsmisbrukslæren.',
        'Terskelen for at vedtak er for urimelige til å opprettholdes er lavere ved '
        'ulovlighetsoppfølging — bygningsmyndighetene plikter å vurdere tiltakets karakter '
        'og grunneierens situasjon konkret.',
    ],
)

# ==============================================================================
# Rt-2002-683 — Vassøy Canning, midlertidig forbud mot tiltak
# Pbl 1985 § 33 (midlertidig forbud) = pbl 2008 §§ 13-1, 13-2, 13-3
# Ratio: Terskelen for midlertidig forbud er lav; tap av byggemulighet gir ikke
# erstatningskrav så lenge forbudet er tidsbegrenset.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2002-683.md',
    new_related=['pbl-13-1', 'pbl-13-2', 'pbl-13-3'],
    new_topics=['midlertidig-forbud', 'plankrav', 'reguleringsplan'],
    new_conclusions=[
        'Terskelen for midlertidig forbud mot tiltak etter § 13-1 er lav — det er '
        'tilstrekkelig at tiltaket kan vanskeliggjøre planarbeidet.',
        'Grunneierens tap av byggemulighet gir ikke erstatningskrav etter § 13-3 '
        'så lenge forbudet er tidsbegrenset (§ 13-2) og ikke påfører et «vesentlig tap» '
        'utover alminnelig reguleringsrisiko.',
    ],
)

# ==============================================================================
# Rt-2003-764 — Reguleringsgaranti, manglende gjennomføring
# Pbl 1985 §§ 31 ff. (reguleringsplan), § 42 (innløsning) = pbl 2008 §§ 12-4, 15-2
# Ratio: Reguleringsplan gir ingen «reguleringsgaranti» — kommunen har ingen plikt
# til å ekspropriere eller gjennomføre planen.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2003-764.md',
    new_related=['pbl-12-4', 'pbl-15-2'],
    new_topics=['reguleringsplan', 'plankrav', 'innlosning'],
    new_conclusions=[
        'En reguleringsplan gir ingen «reguleringsgaranti» — kommunen har ingen plikt '
        'til å ekspropriere eller gjennomføre planen (§ 12-4).',
        'Grunneier har krav på innløsning etter § 15-2 dersom eiendommen ikke kan '
        'utnyttes på regningssvarende måte, men ikke krav på at planen gjennomføres.',
        'Reguleringsplanens rettsvirkning (§ 12-4) er primært negativ: den setter rammer '
        'for arealbruken, men gir ikke positive rettigheter til gjennomføring.',
    ],
)

# ==============================================================================
# Rt-2004-1092 — Eierseksjonering og kommuneplan
# Pbl 1985 §§ om kommuneplan = pbl 2008 §§ 11-6, 11-9, 11-10
# Ratio: Kommuneplanens arealdel har direkte rettsvirkning; bestemmelser etter
# §§ 11-9/11-10 kan regulere arealbruken utover arealformålet alene.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2004-1092.md',
    new_related=['pbl-11-6', 'pbl-11-9', 'pbl-11-10', 'pbl-11-7'],
    new_topics=['kommuneplan', 'plankrav', 'arealformaal', 'seksjonering'],
    new_conclusions=[
        'Kommuneplanens arealdel har direkte rettsvirkning (§ 11-6) og kan utgjøre '
        'selvstendig grunnlag for å nekte tillatelse til eierseksjonering.',
        'Bestemmelser til kommuneplanens arealdel etter §§ 11-9 og 11-10 kan regulere '
        'arealbruken ut over det som følger av arealformålet (§ 11-7) alene.',
    ],
)

# ==============================================================================
# Rt-2005-18 — Bygdøy Sjøbad, eldre reguleringsplaners rettsvirkning
# Pbl 1985 §§ om reguleringsplan = pbl 2008 §§ 12-4, 12-14
# Ratio: Reguleringsplaner har tidsubegrenset rettsvirkning; ingen generell
# tidsbegrensning for gyldighet.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2005-18.md',
    new_related=['pbl-12-4', 'pbl-12-14'],
    new_topics=['reguleringsplan', 'plankrav', 'overgangsbestemmelser'],
    new_conclusions=[
        'Eldre reguleringsplaner vedtatt før pbl 1985 beholder sin rettsvirkning '
        'etter § 12-4 — det gjelder ingen generell tidsbegrensning for gyldigheten.',
        'En reguleringsplan gjelder inntil den oppheves eller erstattes av ny plan '
        'etter § 12-14, uavhengig av planens alder.',
    ],
)

# ==============================================================================
# Rt-2006-179 — Reguleringsplan, innsigelse og domstolsprøving
# Pbl 1985 §§ om vedtakelse av reguleringsplan = pbl 2008 §§ 5-2, 12-10, 12-12
# Ratio: Domstolene kan prøve saksbehandlingsregler fullt ut, men planfaglig
# skjønn er i utgangspunktet unntatt domstolsprøving.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2006-179.md',
    new_related=['pbl-12-10', 'pbl-12-12', 'pbl-5-2'],
    new_topics=['reguleringsplan', 'medvirkning', 'saksbehandling', 'innsigelse'],
    new_conclusions=[
        'Domstolene kan fullt ut prøve om saksbehandlingsreglene er overholdt ved '
        'vedtakelse av reguleringsplan, herunder kravene til medvirkning og offentlig '
        'ettersyn etter § 5-2 og § 12-10.',
        'Selve planfaglig skjønn — valg av arealformål, utnyttelsesgrad mv. — kan '
        'domstolene bare unntaksvis overprøve, da planvedtak er forvaltningens frie skjønn.',
    ],
)

# ==============================================================================
# Rt-2007-257 — Trallfa-dommen, dispensasjon fra LNF
# Pbl 1985 § 7 (dispensasjon) = pbl 2008 § 19-2
# Ratio: Dispensasjonsvurderingen er et fritt skjønn; ved overvekt av hensyn for
# dispensasjon har myndighetene plikt til å avgjøre i samsvar med avveiningen.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2007-257.md',
    new_related=['pbl-19-2', 'pbl-11-7', 'pbl-19-1'],
    new_topics=['dispensasjon', 'LNF-omraade', 'kommuneplan'],
    new_conclusions=[
        'Dispensasjonsvurderingen etter § 19-2 beror på en avveining etter fritt skjønn; '
        'det er glidende overgang mellom vurderingen av om «særlige grunner» foreligger '
        'og om dispensasjon bør gis.',
        'Dersom en overvekt av hensyn taler for dispensasjon, har bygningsmyndighetene '
        'plikt til å avgjøre saken i samsvar med avveiningen.',
    ],
)

# ==============================================================================
# Rt-2007-281 — Konsekvensutredning, manglende utredning som ugyldighetsgrun
# Pbl 1985 om konsekvensutredning = pbl 2008 §§ 4-2, 14-1, 14-2
# Ratio: Mangler ved konsekvensutredningen kan medføre ugyldighet; utredningen
# må gi et forsvarlig beslutningsgrunnlag.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2007-281.md',
    new_related=['pbl-4-2', 'pbl-14-1', 'pbl-14-2', 'pbl-12-10'],
    new_topics=['konsekvensutredning', 'reguleringsplan', 'saksbehandling'],
    new_conclusions=[
        'Kravene til konsekvensutredning etter § 4-2 og kap. 14 er saksbehandlingsregler, '
        'og vesentlige mangler kan medføre ugyldighet etter alminnelige forvaltningsrettslige regler.',
        'Konsekvensutredningen må være tilstrekkelig til å gi et forsvarlig beslutningsgrunnlag — '
        'ikke bare en formell formalitet, men en reell vurdering av miljømessige og '
        'samfunnsmessige konsekvenser.',
    ],
)

# ==============================================================================
# Rt-2008-362 — Naturbetong I, negativ servitutt vs. reguleringsplan
# Pbl 2008 §§ 12-4, 12-7 (reguleringsplan og private rettigheter)
# Ratio: Negativ servitutt om villabebyggelse bortfaller ikke automatisk når
# reguleringsplan åpner for annen bebyggelse. Dissens 3-2.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2008-362.md',
    new_related=['pbl-12-4', 'pbl-12-7'],
    new_topics=['reguleringsplan', 'plankrav', 'privatrettslig'],
    new_conclusions=[
        'Negativ servitutt om «villabebyggelse» bortfaller ikke automatisk når '
        'reguleringsplan etter § 12-4 åpner for annen og mer intensiv bebyggelse.',
        'Plan- og bygningslovens reguleringsplanbestemmelser (§ 12-7) er ikke ment å '
        'avskjære privatrettslige rettigheter som negative servitutter — '
        'byggetillatelse fra kommunen fritar ikke fra privatrettslig ansvar. Dissens 3-2.',
    ],
)

# ==============================================================================
# Rt-2009-661 — Strandlov-dommen, kommuneplanens arealdel og strandsonen
# Pbl 2008 §§ 11-6, 19-2 (kommuneplan, dispensasjon)
# Ratio: Terskelen for dispensasjon fra kommuneplanens arealdel er høy i strandsonen.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2009-661.md',
    new_related=['pbl-11-6', 'pbl-11-7', 'pbl-19-2', 'pbl-1-8'],
    new_topics=['kommuneplan', 'dispensasjon', 'strandsone', 'LNF-omraade'],
    new_conclusions=[
        'Kommuneplanens arealdel har direkte rettsvirkning etter § 11-6, og tiltak '
        'i strid med LNF-arealformålet (§ 11-7) krever dispensasjon etter § 19-2.',
        'Terskelen for dispensasjon fra kommuneplanens arealdel er høy, særlig i '
        'strandsonen der hensynet til allmennhetens tilgang til sjøen (§ 1-8) veier tungt.',
    ],
)

# ==============================================================================
# Rt-2010-1056 — Drangedal, innløsning av eiendom regulert til offentlig formål
# Pbl 1985 § 42 (innløsning) = pbl 2008 § 15-2; pbl 2008 § 12-4
# Ratio: Innløsningsretten inntrer når eiendommen «i vesentlig grad» ikke kan
# utnyttes til planformålet; erstatning fastsettes etter ekspropriasjonserstatningsloven.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2010-1056.md',
    new_related=['pbl-15-2', 'pbl-12-4', 'pbl-12-5'],
    new_topics=['reguleringsplan', 'innlosning', 'arealformaal'],
    new_conclusions=[
        'Innløsningsretten etter § 15-2 inntrer når eiendommen «i vesentlig grad» '
        'ikke kan utnyttes til formålet i reguleringsplanen (§ 12-5).',
        'Erstatningen ved innløsning fastsettes etter ekspropriasjonserstatningsloven; '
        'reguleringsplanens negative rettsvirkning (§ 12-4) utløser innløsningsrett '
        'dersom utnyttingsbegrensningen er vesentlig.',
    ],
)

# ==============================================================================
# Rt-2010-291 — Vangen Eiendom, bruksendring og søknadsplikt
# Pbl 1985 § 93 (bruksendring/søknadsplikt) = pbl 2008 § 20-1
# Ratio: Terskelen for søknadspliktig bruksendring er svært lav; ny bruk som
# skaper behov for myndighetsvurdering er tilstrekkelig.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2010-291.md',
    new_related=['pbl-20-1', 'pbl-20-2'],
    new_topics=['bruksendring', 'soknadsplikt', 'tiltaksbegrep'],
    new_conclusions=[
        'Terskelen for søknadspliktig bruksendring etter § 20-1 er svært lav — '
        'det er tilstrekkelig at den nye bruken skaper behov for bygningsmyndighetene '
        'å vurdere forhold som plan- og bygningsloven skal ivareta.',
        'Dommen utdyper og viderefører Rt-1983-1067 ved å klargjøre at søknadsplikten '
        'inntrer så snart ny bruk berører bygningslovgivningens formål.',
    ],
)

# ==============================================================================
# Rt-2011-228 — Naturbetong II, erstatning for brudd på servitutt
# Pbl 2008 § 12-4 (reguleringsplanens rettsvirkning for private)
# Ratio: Byggetillatelse fritar ikke for privatrettslig ansvar; utbygger som
# brøt servitutt pliktet å avgi fortjeneste som erstatning.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2011-228.md',
    new_related=['pbl-12-4', 'pbl-12-7'],
    new_topics=['reguleringsplan', 'plankrav', 'privatrettslig', 'ulovlighetsoppfoelging'],
    new_conclusions=[
        'Byggetillatelse fra kommunen etter § 12-4 fritar ikke utbygger for '
        'privatrettslig ansvar for brudd på negativ servitutt (villaklausul).',
        'Utbygger som bevisst brøt servitutten ved å oppføre leilighetsbygg måtte '
        'avgi del av nettofortjenesten som erstatning til servitutthaverene.',
    ],
)

# ==============================================================================
# Rt-2015-276 — Bori I, tredjepartsansvar for ansvarlige foretak
# Pbl 2008 §§ 23-1, 23-3 (ansvarlig foretak, kontroll)
# Ratio: Ansvarlig kontrollerende og utførende foretak kan bli erstatningsansvarlig
# overfor boligkjøpere etter alminnelige erstatningsregler for brudd på
# offentligrettslige plikter etter pbl.
# ==============================================================================
update_doc(
    'data/rettspraksis/rt-2015-276.md',
    new_related=['pbl-23-1', 'pbl-23-3', 'pbl-24-1'],
    new_topics=['ansvarsrett', 'tiltaksklasse', 'saksbehandling'],
    new_conclusions=[
        'Ansvarlig kontrollerende og utførende foretak kan bli erstatningsansvarlig '
        'overfor boligkjøpere etter alminnelige erstatningsregler for brudd på '
        'offentligrettslige plikter etter plan- og bygningsloven (§ 23-1).',
        'Det erstatningsrettslige ansvaret er selvstendig og supplerer '
        'det kontraktsrettslige ansvaret mellom utbygger og kjøper.',
    ],
)

print("\nFerdig! Alle 18 Rt-dommer oppdatert.")

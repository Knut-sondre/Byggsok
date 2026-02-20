#!/usr/bin/env python3
"""Generate _index.yaml for tolkningsuttalelser."""

import os
import re
import yaml

BASE_DIR = "/home/user/Byggsok/tolkningsuttalelser/pbl"

# Complete theme mapping based on categorization analysis
THEME_MAP = {
    # === Batch 1: 08-13 ===
    "08_2303-11": "ulovlighetsoppfoelging",
    "10_818-2": "bruksendring",
    "10_2102-3": "avstand-spesialtiltak",
    "10_2664-2": "avstand-hovedregel",
    "10_3101-3": "saksbehandling",
    "11_312-2": "infrastruktur-tilknytning",
    "11_751-2": "bruksendring",
    "11_752-2": "ansvarsrett",
    "11_814-2": "soknadsplikt",
    "11_975-2": "unntak-soknadsplikt",
    "11_988-2": "soknadsplikt",
    "11_1082-2": "saksbehandling",
    "11_1161-2": "midlertidige-tiltak",
    "11_1426-3": "bortfall-av-tillatelse",
    "11_2390-2": "unntak-soknadsplikt",
    "11_2417-2": "frittliggende-smaabygg",
    "12_893-4": "ulovlighetsoppfoelging",
    "12_994-2": "avstand-spesialtiltak",
    "12_1270-3": "bruksendring",
    "12_1894-5": "ulovlighetsoppfoelging",
    "12_1934-2": "soknadsplikt",
    "12_2853-2": "frittliggende-smaabygg",
    "12_5919": "fradeling",
    "13_1048-2": "eksisterende-byggverk",
    "13_1162-2": "ulovlighetsoppfoelging",
    "13_1170-2": "fradeling",
    "13_1178-2": "avstand-spesialtiltak",
    "13_1672-2": "ulovlighetsoppfoelging",
    "13_1705-2": "frittliggende-smaabygg",
    "13_2629-2": "ulovlighetsoppfoelging",

    # === Batch 2: 14_ ===
    "14_1269-3": "midlertidige-tiltak",
    "14_1327-2": "soknadsplikt",
    "14_1518-6": "midlertidige-tiltak",
    "14_1518-7": "unntak-soknadsplikt",
    "14_1799-1": "avstand-hovedregel",
    "14_1967": "avstand-hovedregel",
    "14_3005-2": "bortfall-av-tillatelse",
    "14_4365-3": "ulovlighetsoppfoelging",
    "14_5428-2": "soknadsplikt",
    "14_5639-2": "saksbehandling",
    "14_5812-2": "bortfall-av-tillatelse",
    "14_6352-3": "soknadsplikt",
    "14_7093-2": "bruksendring",
    "14_7246-2": "soknadsplikt",

    # === Batch 3: 15-17 ===
    "15_1439-2": "bruksendring",
    "15_1665": "soknadsplikt",
    "15_2054-3": "avstand-spesialtiltak",
    "15_3058-22": "naturfare",
    "15_3058-7": "naturfare",
    "15_3246-2": "avstand-hovedregel",
    "15_3336-2": "avstand-hovedregel",
    "15_3470-2": "fradeling",
    "15_3516-2": "soknadsplikt",
    "15_4533-2": "ansvarsrett",
    "15_4556-2": "nabosamtykke-plassering",
    "15_4686-2": "soknadsplikt",
    "15_4970-2": "naturfare",
    "15_5258-2": "nabosamtykke-plassering",
    "15_5579-2": "bruksendring",
    "16_603-2": "bruksendring",
    "16_1011-2": "ulovlighetsoppfoelging",
    "16_2147-2": "avstand-spesialtiltak",
    "16_2408-2": "saksbehandling",
    "16_2522-2": "avstand-hovedregel",
    "16_4082-2": "bortfall-av-tillatelse",
    "16_4117-2": "ulovlighetsoppfoelging",
    "16_4576-3": "fradeling",
    "16_4663-2": "bortfall-av-tillatelse",
    "16_4744-3": "ansvarsrett",
    "17_1339-2": "frittliggende-smaabygg",
    "17_1398-2": "unntak-soknadsplikt",
    "17_1530-2": "avstand-spesialtiltak",
    "17_1539-2": "avstand-hovedregel",
    "17_3912-2": "bruksendring",
    "17_5042-2": "frittliggende-smaabygg",
    "17_5351-2": "midlertidige-tiltak",

    # === Batch 4: 18-19 ===
    "18_947-2": "nabosamtykke-plassering",
    "18_1556-2": "midlertidige-tiltak",
    "18_1639-3": "bruksendring",
    "18_1979-2": "avstand-hovedregel",
    "18_2257-2": "frittliggende-smaabygg",
    "18_2317-2": "avstand-hovedregel",
    "18_2456-2a": "saksbehandling",
    "18_2456-2b": "saksbehandling",
    "18_2978-2": "soknadsplikt",
    "18_3013-2": "soknadsplikt",
    "18_3055-2": "soknadsplikt",
    "18_3480-3": "soknadsplikt",
    "18_3560-2a": "fradeling",
    "18_3560-2b": "fradeling",
    "18_4018-2": "nabosamtykke-plassering",
    "18_4271-7": "frittliggende-smaabygg",
    "18_4565-2": "frittliggende-smaabygg",
    "18_4685-5": "avstand-hovedregel",
    "18_5118-2": "avstand-hovedregel",
    "19_1277-2": "bortfall-av-tillatelse",
    "19_1277-6": "bortfall-av-tillatelse",
    "19_1316-2": "grad-av-utnytting",
    "19_2280-2": "avstand-hovedregel",
    "19_2549-2": "soknadsplikt",
    "19_4613-3": "frittliggende-smaabygg",
    "19_5689-3": "unntak-soknadsplikt",
    "19_6163-2": "frittliggende-smaabygg",

    # Additional 18-19 files from batch 4
    "18_116-2": "infrastruktur-tilknytning",
    "18_188-2": "fradeling",
    "18_416-2": "ulovlighetsoppfoelging",
    "18_576-2": "fradeling",
    "18_663-2": "infrastruktur-tilknytning",
    "18_760-2": "ulovlighetsoppfoelging",
    "18_1048-2": "bortfall-av-tillatelse",
    "18_1100-2": "saksbehandling",
    "18_1258-3": "ulovlighetsoppfoelging",
    "18_2110-2": "ferdigattest",
    "18_2381-2": "tilsyn",
    "18_2518-3": "ulovlighetsoppfoelging",
    "18_2903-2": "ulovlighetsoppfoelging",
    "18_3127-2": "ansvarsrett",
    "18_3392-2": "ansvarsrett",
    "18_3489-2": "infrastruktur-tilknytning",
    "18_3604-2": "ulovlighetsoppfoelging",
    "18_4106-4": "ulovlighetsoppfoelging",
    "18_4217-2": "ansvarsrett",
    "18_4534-5": "ferdigattest",
    "19_2122-2": "ulovlighetsoppfoelging",
    "19_3055-3": "naturfare",
    "19_3453-2": "saksbehandling",
    "19_3695-2": "fradeling",
    "19_4155-2": "naturfare",
    "19_4278-5": "saksbehandling",
    "19_4335-2": "ferdigattest",
    "19_5185-2": "infrastruktur-tilknytning",

    # === Batch 5: 20_ ===
    "20_157-2": "ulovlighetsoppfoelging",
    "20_281-2": "avstand-spesialtiltak",
    "20_1085-3": "bortfall-av-tillatelse",
    "20_1261-3": "bortfall-av-tillatelse",
    "20_1282-2": "ansvarsrett",
    "20_1933-2": "saksbehandling",
    "20_2310-2": "frittliggende-smaabygg",
    "20_2614-2": "infrastruktur-tilknytning",
    "20_2647-6": "ulovlighetsoppfoelging",
    "20_2889-2": "bortfall-av-tillatelse",
    "20_3201-2": "infrastruktur-tilknytning",
    "20_3307-4": "nabosamtykke-plassering",
    "20_3555-2": "naturfare",
    "20_3566-2": "ulovlighetsoppfoelging",
    "20_3588-2": "infrastruktur-tilknytning",
    "20_3847-2": "fradeling",
    "20_3940-2": "infrastruktur-tilknytning",
    "20_4142-3": "nabovarsling",
    "20_4288-3": "avstand-spesialtiltak",
    "20_4414-3": "bruksendring",
    "20_4574-2": "fradeling",
    "20_4715-3": "soknadsplikt",
    "20_4873-2": "infrastruktur-tilknytning",
    "20_5003-2": "naturfare",
    "20_5233-2": "fradeling",
    "20_5393-2": "tilsyn",
    "20_5444-2": "ulovlighetsoppfoelging",
    "20_5489-2": "infrastruktur-tilknytning",
    "20_5658-2": "bortfall-av-tillatelse",
    "20_5854-2": "grad-av-utnytting",
    "20_6033-2": "soknadsplikt",
    "20_6052-2": "infrastruktur-tilknytning",
    "20_6128-2": "ulovlighetsoppfoelging",
    "20_6276-2": "grad-av-utnytting",
    "20_6671-4": "avstand-hovedregel",
    "20_6700-2": "ansvarsrett",
    "20_6860-2": "infrastruktur-tilknytning",
    "20_6983-2": "infrastruktur-tilknytning",
    "20_7210-2": "infrastruktur-tilknytning",
    "20_7338-2": "ferdigattest",
    "20_7460-2": "ferdigattest",
    "20_7646-4": "saksbehandling",
    "20_7699-2": "saksbehandling",

    # === Batch 6: 21-22 ===
    "21_593-3": "soknadsplikt",
    "21_790-3": "dispensasjon",
    "21_808-3": "ferdigattest",
    "21_1713-3": "saksbehandling",
    "21_1883-4": "saksbehandling",
    "21_2119-3": "infrastruktur-tilknytning",
    "21_2860-2": "plankrav",
    "21_2929-3": "soknadsplikt",
    "21_2992-6": "ulovlighetsoppfoelging",
    "21_3344-4": "nabosamtykke-plassering",
    "21_3636-3": "frittliggende-smaabygg",
    "21_3943": "rekkefolgekrav",
    "21_4245-2": "unntak-soknadsplikt",
    "21_4304-2": "soknadsplikt",
    "21_4613-2": "soknadsplikt",
    "21_4861-2": "avstand-spesialtiltak",
    "21_5393-2": "ulovlighetsoppfoelging",
    "21_5812-2": "midlertidige-tiltak",
    "22_675-2": "nabovarsling",
    "22_729-4a": "saksbehandling",
    "22_729-4b": "saksbehandling",
    "22_732-2": "infrastruktur-tilknytning",
    "22_734-2": "fradeling",
    "22_735-2": "infrastruktur-tilknytning",
    "22_916-4": "frittliggende-smaabygg",
    "22_1002-2": "saksbehandling",
    "22_1011-3": "infrastruktur-tilknytning",
    "22_1025-2": "soknadsplikt",
    "22_1044-2": "unntak-soknadsplikt",
    "22_1353-2": "avstand-spesialtiltak",
    "22_1354-2a": "saksbehandling",
    "22_1354-2b": "saksbehandling",
    "22_1407-2": "infrastruktur-tilknytning",
    "22_1459-4": "saksbehandling",
    "22_1719-2": "estetikk",
    "22_1813-9": "soknadsplikt",
    "22_1943-2": "eksisterende-byggverk",
    "22_2504-4": "saksbehandling",
    "22_2520-2": "soknadsplikt",
    "22_2641-4": "ulovlighetsoppfoelging",
    "22_2740-3": "nabosamtykke-plassering",
    "22_3006": "soknadsplikt",
    "22_3218-4": "tilsyn",
    "22_3277-3": "nabosamtykke-plassering",
    "22_3414-2": "ferdigattest",
    "22_3756-2": "ferdigattest",
    "22_3796-3": "soknadsplikt",
    "22_4016-2": "infrastruktur-tilknytning",
    "22_4185-2": "eksisterende-byggverk",
    "22_4566-6": "gebyr",
    "22_4570-2": "bruksendring",
    "22_4963-4": "saksbehandling",
    "22_5049-8": "bortfall-av-tillatelse",
    "22_5196-6": "infrastruktur-tilknytning",
    "22_5204-4": "fradeling",
    "22_5570-2": "saksbehandling",
    "22_5620-3a": "soknadsplikt",
    "22_5620-3b": "soknadsplikt",
    "22_5989-2": "midlertidige-tiltak",
    "22_5998-3": "infrastruktur-tilknytning",
    "22_6331-4": "avstand-spesialtiltak",
    "22_6368-4": "frittliggende-smaabygg",
    "22_6460-3": "saksbehandling",
    "22_6544-2": "infrastruktur-tilknytning",
    "22_6571-3": "infrastruktur-tilknytning",
    "22_6745-2": "midlertidige-tiltak",
    "22_6880-2": "eksisterende-byggverk",
    "22_7365-2": "bruksendring",
    "22_7494-2": "nabovarsling",
    "22_7831-2": "grad-av-utnytting",
    "22_7841-2": "eksisterende-byggverk",

    # === Batch 7: 23-25, 98, special ===
    "23_412-3": "avstand-spesialtiltak",
    "23_432-3": "saksbehandling",
    "23_931-2": "soknadsplikt",
    "23_1069": "saksbehandling",
    "23_1487": "fradeling",
    "23_1820": "ansvarsrett",
    "23_1848": "grad-av-utnytting",
    "23_1999-2": "nabosamtykke-plassering",
    "23_2123-2": "saksbehandling",
    "23_2199-2": "infrastruktur-tilknytning",
    "23_2210-2": "nabosamtykke-plassering",
    "23_2429-2": "infrastruktur-tilknytning",
    "23_2527": "eksisterende-byggverk",
    "23_2595-4": "infrastruktur-tilknytning",
    "23_2680-2": "bruksendring",
    "23_2723-2": "saksbehandling",
    "23_2860-2a": "saksbehandling",
    "23_2860-2b": "saksbehandling",
    "23_3414-2": "soknadsplikt",
    "23_3505-4": "nabosamtykke-plassering",
    "23_3661-3": "ansvarsrett",
    "23_4274-3": "bruksendring",
    "23_4413-2": "infrastruktur-tilknytning",
    "23_4541": "saksbehandling",
    "23_4583-2": "avstand-hovedregel",
    "23_4597-2": "bruksendring",
    "23_4688-3": "tilsyn",
    "23_5028": "gebyr",
    "23_5177": "estetikk",
    "23_5218": "ulovlighetsoppfoelging",
    "23_5451": "ansvarsrett",
    "23_5576-3": "tilsyn",
    "23_5591-2": "avstand-hovedregel",
    "23_5655-3": "saksbehandling",
    "23_5906-2": "eksisterende-byggverk",
    "24_183-4": "ulovlighetsoppfoelging",
    "24_562": "soknadsplikt",
    "24_744": "midlertidige-tiltak",
    "24_797": "dispensasjon",
    "24_969": "saksbehandling",
    "24_1648": "plankrav",
    "24_1787": "fradeling",
    "24_2387": "avstand-hovedregel",
    "24_2400-2": "infrastruktur-tilknytning",
    "24_2470": "infrastruktur-tilknytning",
    "24_2555": "midlertidige-tiltak",
    "24_3279": "strandsone",
    "24_4130": "gebyr",
    "24_4205-5": "infrastruktur-tilknytning",
    "24_4458": "ferdigattest",
    "25_359-4": "ferdigattest",
    "25_386": "infrastruktur-tilknytning",
    "25_584-3": "ferdigattest",
    "25_920-2": "saksbehandling",
    "98_6718": "dispensasjon",
    "201011320EOTKH_GUH": "soknadsplikt",
    "id2979859": "soknadsplikt",
    "id2991611": "infrastruktur-tilknytning",

    # === Previously unmapped files ===
    "14_1518": "midlertidige-tiltak",
    "14_1637": "naturfare",
    "14_2837-2": "ulovlighetsoppfoelging",
    "14_4385-2": "saksbehandling",
    "14_4467-4": "rekkefolgekrav",
    "14_6631-7": "ulovlighetsoppfoelging",
    "14_6652-2": "eksisterende-byggverk",
    "15_1054-2": "eksisterende-byggverk",
    "15_1054-7": "gebyr",
    "15_3974-2": "bortfall-av-tillatelse",
    "15_5686-3": "grad-av-utnytting",
    "16_524-2": "bruksendring",
    "16_1447-2": "infrastruktur-tilknytning",
    "16_1798-2": "ansvarsrett",
    "16_2137": "plankrav",
    "16_2279-2": "saksbehandling",
    "16_2557-2": "saksbehandling",
    "16_2572-2": "saksbehandling",
    "16_3302-2": "saksbehandling",
    "16_3588-2": "saksbehandling",
    "16_3679-2": "nabovarsling",
    "16_3856-2": "ferdigattest",
    "16_4200-2": "avstand-hovedregel",
    "16_5325-2": "naturfare",
    "16_5378-3": "saksbehandling",
    "16_5523-2": "ansvarsrett",
    "17_402-8": "estetikk",
    "17_549-2": "plankrav",
    "17_1253-25": "avstand-spesialtiltak",
    "17_1486-2": "ferdigattest",
    "17_1557-2": "fradeling",
    "17_1722-2": "infrastruktur-tilknytning",
    "17_2108-2": "saksbehandling",
    "17_3005-2": "ulovlighetsoppfoelging",
    "17_4308-2": "ansvarsrett",
    "17_4707-2": "bortfall-av-tillatelse",
    "17_4867-2": "bortfall-av-tillatelse",
    "18_1449-2": "ansvarsrett",
    "18_1851-2": "bortfall-av-tillatelse",
    "18_2389-2": "infrastruktur-tilknytning",
    "18_2402-6": "ansvarsrett",
    "18_3286-2": "ulovlighetsoppfoelging",
    "18_3424-2": "infrastruktur-tilknytning",
    "18_3451-2": "bortfall-av-tillatelse",
    "18_3496-2": "saksbehandling",
    "18_4121-2": "saksbehandling",
    "18_5344-13": "eksisterende-byggverk",
    "19_1117-2": "bortfall-av-tillatelse",
    "19_1856-8": "ulovlighetsoppfoelging",
    "19_2614-8": "bortfall-av-tillatelse",
    "19_3602-3": "bortfall-av-tillatelse",
    "19_3943-4": "estetikk",
    "19_4093-4": "ulovlighetsoppfoelging",
    "19_5053-3": "naturfare",
    "19_5102-2": "tilsyn",
    "19_5385-3": "bortfall-av-tillatelse",
    "20_130-2": "gebyr",
    "20_568-2": "ulovlighetsoppfoelging",
    "20_2620-2": "infrastruktur-tilknytning",
    "20_2888-4": "infrastruktur-tilknytning",
    "20_3746-4": "saksbehandling",
    "20_3814-4": "infrastruktur-tilknytning",
    "20_4795-3": "ulovlighetsoppfoelging",
    "20_5393": "nabovarsling",
    "20_6272-4": "fradeling",
    "20_6894-2": "ulovlighetsoppfoelging",
    "20_6897-2": "infrastruktur-tilknytning",
}

# Theme definitions
THEMES = {
    "soknadsplikt": {
        "title": "Søknadsplikt",
        "description": "Hva er søknadspliktig? Spesifikke tiltak og tiltaksbegrep",
        "paragraphs": ["§ 20-1", "§ 20-2", "§ 20-3"],
    },
    "unntak-soknadsplikt": {
        "title": "Unntak fra søknadsplikt",
        "description": "Tiltak unntatt fra søknadsplikt, størrelsesbegrensninger",
        "paragraphs": ["§ 20-5", "SAK10 § 4-1", "SAK10 § 4-2"],
    },
    "bruksendring": {
        "title": "Bruksendring",
        "description": "Endring av bruk, definisjon av boenhet, hyblifisering, korttidsutleie",
        "paragraphs": ["§ 20-1 bokstav d", "SAK10 § 2-1", "§ 31-2"],
    },
    "midlertidige-tiltak": {
        "title": "Midlertidige tiltak",
        "description": "Midlertidige og flyttbare konstruksjoner: campingvogn, kontorvogn, husbåt",
        "paragraphs": ["§ 20-1 bokstav j", "§ 20-5", "§ 30-5"],
    },
    "avstand-hovedregel": {
        "title": "Avstandskrav – hovedregel",
        "description": "4-metersregelen, høydeberegning, måling av avstand, gesimshøyde",
        "paragraphs": ["§ 29-4 andre ledd"],
    },
    "frittliggende-smaabygg": {
        "title": "Frittliggende småbygg",
        "description": "Garasje, uthus, bod, levegg nær grense – hva er frittliggende?",
        "paragraphs": ["§ 29-4 tredje ledd bokstav b", "TEK17 § 6-4"],
    },
    "nabosamtykke-plassering": {
        "title": "Nabosamtykke og plassering",
        "description": "Kommunal godkjenning nærmere grense, nabosamtykke, tinglysing",
        "paragraphs": ["§ 29-4 tredje ledd bokstav a"],
    },
    "avstand-spesialtiltak": {
        "title": "Avstandskrav – spesialtiltak",
        "description": "Støttemur, terrenginngrep, rørledninger, eksisterende bygg og avstand",
        "paragraphs": ["§ 29-4", "§ 31-2", "§ 19-2"],
    },
    "ulovlighetsoppfoelging": {
        "title": "Ulovlighetsoppfølging",
        "description": "Ulovlige tiltak, pålegg, tvangsmulkt, overtredelsesgebyr",
        "paragraphs": ["kap. 32"],
    },
    "saksbehandling": {
        "title": "Saksbehandling",
        "description": "Saksbehandlingsregler, tidsfrister, samordning",
        "paragraphs": ["§ 21-2", "§ 21-4", "§ 21-5", "§ 21-6", "§ 21-7"],
    },
    "infrastruktur-tilknytning": {
        "title": "Infrastruktur og tilknytning",
        "description": "Krav til vei, vann, avløp og atkomst",
        "paragraphs": ["kap. 27", "§ 18-1"],
    },
    "bortfall-av-tillatelse": {
        "title": "Bortfall av tillatelse",
        "description": "Bortfall av byggetillatelse, forlengelse av frist",
        "paragraphs": ["§ 21-9"],
    },
    "fradeling": {
        "title": "Fradeling",
        "description": "Fradeling og eiendomsendring, opprettelse av ny eiendom",
        "paragraphs": ["§ 26-1"],
    },
    "eksisterende-byggverk": {
        "title": "Eksisterende byggverk",
        "description": "Tiltak på eksisterende bygninger, unntak fra tekniske krav",
        "paragraphs": ["kap. 31"],
    },
    "ansvarsrett": {
        "title": "Ansvarsrett",
        "description": "Ansvar og kontroll i byggesaker, selvbygger",
        "paragraphs": ["kap. 23", "kap. 24"],
    },
    "ferdigattest": {
        "title": "Ferdigattest",
        "description": "Ferdigattest og midlertidig brukstillatelse",
        "paragraphs": ["§ 21-10"],
    },
    "naturfare": {
        "title": "Naturfare",
        "description": "Sikkerhet mot naturpåkjenninger, kvikkleire, ras, flom",
        "paragraphs": ["§ 28-1", "§ 28-5"],
    },
    "grad-av-utnytting": {
        "title": "Grad av utnytting",
        "description": "BYA, BRA, gesimshøyde, utnyttingsgrad",
        "paragraphs": ["TEK17 kap. 5", "SAK10 § 6-2"],
    },
    "tilsyn": {
        "title": "Tilsyn",
        "description": "Kommunalt tilsyn med byggesaker",
        "paragraphs": ["kap. 25"],
    },
    "nabovarsling": {
        "title": "Nabovarsling",
        "description": "Krav til nabovarsel i byggesaker",
        "paragraphs": ["§ 21-3"],
    },
    "gebyr": {
        "title": "Gebyr",
        "description": "Gebyr for byggesaksbehandling, tilleggsgebyr, klage på gebyr",
        "paragraphs": ["§ 33-1"],
    },
    "estetikk": {
        "title": "Estetikk",
        "description": "Visuelle kvaliteter, arkitektonisk utforming",
        "paragraphs": ["§ 29-2"],
    },
    "plankrav": {
        "title": "Plankrav",
        "description": "Plankrav, reguleringsplan, overgangsbestemmelser",
        "paragraphs": ["kap. 11", "kap. 12"],
    },
    "strandsone": {
        "title": "Strandsone",
        "description": "Byggeforbud i 100-metersbeltet",
        "paragraphs": ["§ 1-8"],
    },
    "dispensasjon": {
        "title": "Dispensasjon",
        "description": "Dispensasjon fra plan og bygningslovgivning",
        "paragraphs": ["§ 19-2"],
    },
    "rekkefolgekrav": {
        "title": "Rekkefølgekrav",
        "description": "Rekkefølgekrav og utbyggingsavtaler",
        "paragraphs": ["kap. 17"],
    },
}


def extract_metadata(filepath):
    """Extract title, source URL, and reference from a tolkningsuttalelse file."""
    title = ""
    source = ""
    reference = ""

    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines[:10]:
        line = line.strip()
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        elif line.startswith("**Kilde:**"):
            source = line.replace("**Kilde:**", "").strip()
        elif line.startswith("**Referanse:**"):
            reference = line.replace("**Referanse:**", "").strip()

    return title, source, reference


def main():
    files = sorted(os.listdir(BASE_DIR))
    md_files = [f for f in files if f.endswith(".md") and f != "README.md"]

    # Build file entries
    file_entries = {}
    unmapped = []

    for filename in md_files:
        key = filename.replace(".md", "")
        filepath = os.path.join(BASE_DIR, filename)
        title, source, reference = extract_metadata(filepath)
        theme = THEME_MAP.get(key)

        if not theme:
            unmapped.append(key)
            continue

        file_entries[key] = {
            "title": title,
            "theme": theme,
            "reference": reference,
            "source": source,
        }

    # Build the YAML structure
    index = {
        "themes": {},
        "files": {},
    }

    # Add theme definitions
    for theme_id, theme_def in THEMES.items():
        index["themes"][theme_id] = theme_def

    # Add file entries sorted by theme then filename
    for key in sorted(file_entries.keys()):
        index["files"][key] = file_entries[key]

    # Write YAML
    output_path = os.path.join(BASE_DIR, "_index.yaml")
    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(
            index,
            f,
            default_flow_style=False,
            allow_unicode=True,
            sort_keys=False,
            width=120,
        )

    print(f"Generated _index.yaml with {len(file_entries)} file entries")
    print(f"Themes: {len(THEMES)}")

    if unmapped:
        print(f"\nUnmapped files ({len(unmapped)}):")
        for u in unmapped:
            print(f"  - {u}")

    # Print theme distribution
    theme_counts = {}
    for entry in file_entries.values():
        t = entry["theme"]
        theme_counts[t] = theme_counts.get(t, 0) + 1

    print("\nTheme distribution:")
    for t, c in sorted(theme_counts.items(), key=lambda x: -x[1]):
        print(f"  {t}: {c}")


if __name__ == "__main__":
    main()

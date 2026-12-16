Level: 2 (Standaard)
Served: examples/dashboards/2/index.html

De prompt: "/forge-design dashboard voor ons supportteam van de fietsonderdelen-webshop: hoeveel tickets er openstaan, hoe snel we antwoorden en waar het misgaat. Niveau 2."

## Audience

- Wie: de teamleider support en de vier medewerkers, aan het begin van de dienst, op een laptop.
- Moment: elke ochtend, en op maandag over de hele week.
- Beslissingen: wie pakt de oudste tickets, moet er iemand bij op retouren, gaat het beter dan vorige week.
- Scherm: nieuw, naast de ticketlijst.

## Numbers

| number | definition | source | unit | period | compared with | form |
| --- | --- | --- | --- | --- | --- | --- |
| Open tickets | tickets met status open of wacht-op-ons aan het eind van de periode | seed: `tickets.status` | tickets | gekozen periode | de periode ervoor | tegel + sparkline |
| Eerste antwoord, mediaan | mediaan van eerste reactie min aangemaakt, alleen werkuren | seed: `tickets.first_reply_at` | minuten | gekozen periode | de periode ervoor | tegel + sparkline |
| Opgelost binnen 24 uur | opgeloste tickets met opgelost min aangemaakt onder 24 uur, gedeeld door alle opgeloste | seed: `tickets.solved_at` | % | gekozen periode | de periode ervoor | tegel + sparkline |
| Tevredenheid | gemiddelde van de enquête na het oplossen | seed: `csat.score` | punten van 5 | gekozen periode | de periode ervoor | tegel + sparkline |
| Nieuw en opgelost per dag | aantal aangemaakt en aantal opgelost per dag | seed: `tickets.created_at`, `tickets.solved_at` | tickets | gekozen periode | elkaar | lijn, nieuw gestippeld |
| Tickets per onderwerp | nieuwe tickets per onderwerp-label | seed: `tickets.topic` | tickets | gekozen periode | - | liggende staven |
| Wachten het langst | open tickets zonder antwoord, oudste eerst, 5 stuks | seed: `tickets` | uren | nu | - | tabel |

## Charts

- Nieuw en opgelost: twee lijnen op één as, nieuw gestippeld en grijs, opgelost in de accentkleur: het gat ertussen is de stapel.
- Onderwerpen: liggende staven, gesorteerd, want de namen zijn lang en het gaat om de volgorde.
- Tegels: het verschil met de periode ervoor staat erbij als "beter" of "slechter", niet als pijl omhoog of omlaag.

## Built

| item | where | how |
| --- | --- | --- |
| numbers | examples/dashboards/2/index.html:48 | vier tegels met verschil |
| chart | examples/dashboards/2/index.html:129 | lijnen, ../shared/charts.js |
| table | examples/dashboards/2/index.html:70 | wachten het langst |
| sparkline | examples/dashboards/2/index.html:124 | per tegel de dagen van de periode |
| period filter | examples/dashboards/2/index.html:42 | links met GET ?periode=, wissel zonder herladen |
| states | examples/dashboards/2/index.html:142 | skeleton van dezelfde vorm, aria-busy, vervagen bij wissel |

## Checks

- dashcheck.py --level 2: exit 0, 7 numbers
- dashbuilt.py --level 2: exit 0
- uxcheck.py --fail-on low: 0 findings

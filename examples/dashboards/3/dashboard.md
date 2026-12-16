Level: 3 (Rich)
Served: examples/dashboards/3/index.html

The prompt: "/forge-design dashboard for our solar co-op: what our rooftops make today, live, which roofs do best and when the sun pays off. Go rich."

## Audience

- Who: the co-op's volunteer board and any member who opens the app; on a laptop at home, now and then on a phone.
- Moment: during the day, to see the panels work; once a month for the board meeting.
- Decisions: which roof needs a check, when to run the shared washing machines and charge the bikes, whether the year beats last year.
- Screen: new, the app's home.

## Numbers

| number | definition | source | unit | period | compared with | form |
| --- | --- | --- | --- | --- | --- | --- |
| Generated | kWh all rooftops made, from the inverter readings | seed: `readings.kwh` | kWh | chosen period | same period last year | tile + sparkline, counts up |
| Used in the neighbourhood | kWh used by members at the hour it was made, over kWh made | seed: `readings`, `meters` | % | chosen period | last year, in points | tile + sparkline |
| Sold to the grid | kWh made minus kWh used nearby | seed: `readings`, `meters` | kWh | chosen period | last year, no good direction | tile + sparkline |
| Members saved | kWh used nearby times the member tariff saving | seed: `readings`, `tariffs` | EUR | chosen period | last year | tile + sparkline |
| Generated per hour | kWh per hour (per day for 7 and 30 days) | seed: `readings.kwh` | kWh | chosen period | same day last year, dashed | line, draws in, morphs on each live reading |
| Best rooftops | kWh per rooftop today, highest first | seed: `readings` by `roof_id` | kWh | today | each other | bars, drill-down to the hours of one roof |
| When the sun pays off | average kWh per weekday and hour | seed: `readings` | kWh | last 4 weeks | each other | value matrix |

## Charts

- Generated: a line, today in green against last year dashed in grey; it draws in once and the last point moves when a new reading comes in.
- Best rooftops: sorted bars, each a link; a click opens the roof's hourly table below, the other bars go grey.
- When the sun pays off: a matrix of weekday by hour, the darker the more; the number stays in each cell.
- Live: a new reading every 30 seconds; it stops in a hidden tab and on Pause.

## Built

| item | where | how |
| --- | --- | --- |
| numbers | examples/dashboards/3/index.html:60 | four tiles, each a link to its panel |
| chart | examples/dashboards/3/index.html:149 | line, ../shared/charts.js |
| table | examples/dashboards/3/index.html:80 | a roof's readings per hour |
| sparkline | examples/dashboards/3/index.html:134 | per tile, the period's own series |
| period filter | examples/dashboards/3/index.html:53 | links with GET ?period=, switched without a reload |
| states | examples/dashboards/3/index.html:179 | skeleton of the same shape, aria-busy, fade on a switch |
| draws in and morphs | examples/dashboards/shared/dash.css:156, examples/dashboards/3/index.html:216 | stroke-dashoffset once, then the last point tweens to the new reading |
| drill-down | examples/dashboards/3/index.html:159 | #roof-KEY opens the roof's hours |
| comparison | examples/dashboards/3/index.html:147 | last year as a dashed line, last year on every tile |
| value matrix | examples/dashboards/3/index.html:182 | weekday by hour |
| live refresh | examples/dashboards/3/index.html:208 | every 30 s, skipped when paused or the tab is hidden |

## Checks

- dashcheck.py --level 3: exit 0, 7 numbers
- dashbuilt.py --level 3: exit 0
- uxcheck.py --fail-on low: 0 findings

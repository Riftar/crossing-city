# Crossing City

Explore how road capacity and staggered departures change traffic in a
simulated neighborhood. Seeded commuters travel between homes and workplaces,
choose routes based on street congestion, and queue for shared road cells.

## Quick start

Requires Python 3.9 or newer. Run from the project folder.

```sh
python3 crossing_city.py
python3 crossing_city.py --html city.html
python3 -m unittest discover -s tests -v
```

Open `city.html` in a browser. It starts at the peak queue so you can see
where congestion formed. Select **Restart**, **Play**, **Step**, or use
the timeline slider. Road numbers count commuters currently on each cell.

Run these three policies with the same seed and compare the summaries.

```sh
python3 crossing_city.py --seed 42 --capacity 1 --stagger 1
python3 crossing_city.py --seed 42 --capacity 4 --stagger 1
python3 crossing_city.py --seed 42 --capacity 1 --stagger 12
```

## Model

The map is a stylized neighborhood with six housing clusters, six workplaces,
and an intersecting street grid. Each household has one commuter. Assignments
are reproducible by seed. The road capacity is arrivals per cell per tick.
Agents who cannot enter the next cell wait on their current cell. Route costs
include active road load when a commuter starts the trip. The departure window
spreads eligible departures over ticks and applies to both directions.

Each model day has 48 ticks. Trips to work add four budget units and daily
road upkeep costs six units per unit of road capacity. The model is for
comparing policies within the simulation. It uses fictional geography,
population, and budget values.

Use `--json` to export all frames and `python3 fixtures/generate.py` to
regenerate the bundled scenarios. The simulator and browser replay work
offline without third-party packages. MIT licensed.

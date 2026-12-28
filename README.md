# AI Inference Funding Tracker

Who is funding the companies that run AI models for others, how much are they paying, and which investors keep appearing? This project turns 15 funding rounds from 2026 into a workbook and a [one-page brief](brief.pdf).

## Results

- **15 rounds, 11 companies, USD 10.3 billion.** Rounds of USD 150 million or less are 6 of the 15 but only 4% of the money.
- **Valuations of about 16 to 20 times yearly run rate** in the 4 rounds where both figures are public. All 4 raised USD 355 million or more, so they say little about small rounds.
- **NVIDIA backed 7 of the 11 companies.** Accel backed 3: Modal, RadixArk and Simplismart.
- Valuations rose 1.8 to 4.4 times between one round and the next.

## Files

- [`rounds.csv`](rounds.csv): one row per round, with its source, investors and notes
- `tracker.xlsx`: the rounds with multiples as formulas, and the investor map
- `tracker.py`: builds the workbook and the brief
- `test_tracker.py`: checks the sums, the investor names and that the brief fits one page

## Limits

- This is a sample found through public search on 29 December 2026, not the whole market.
- Several sources are news reports or funding trackers, not company statements. Investor lists can be partial.
- Run rates are company or press claims, often "more than" a figure, so the multiples are upper limits. fal's comes from one unnamed person quoted by Bloomberg.
- Baseten's run rate (a press estimate) and Together AI's bookings (not revenue) are left out of the multiples.
- Baseten sold shares at two prices in its Series F and Series G. The table keeps both, and the step-ups use the higher one.
- Most sources do not say whether a valuation is before or after the new money.

## Run

```bash
pip install -r requirements.txt
python tracker.py
pytest
```

<div align="center">

# Personal Dashboard

**Your health, money and habits in one place, on your own server.**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

[Features](#features) · [Quick start](#quick-start) · [Importing data](#importing-data) · [Development](#development)

<img src="./docs/investments.png" alt="Investments page with totals across brokers, allocation and portfolio growth" width="100%">

</div>

## Screenshots

All numbers shown are demo data.

| Weight | Macros |
| :---: | :---: |
| <img src="./docs/weight.png" alt="Weight page with summary cards, goal progress and trend chart"> | <img src="./docs/macros.png" alt="Macros page with daily calories and protein against a goal"> |
| **Workouts** | **Wallet** |
| <img src="./docs/workouts.png" alt="Workouts page with training calendar and sessions by weekday"> | <img src="./docs/wallet.png" alt="Wallet page with cash flow chart and transactions"> |
| **Salary** | **Mastery** |
| <img src="./docs/salary.png" alt="Salary page with budget table, allocation and spending charts"> | <img src="./docs/mastery.png" alt="Mastery page with activities, hours per month and logged hours"> |

Every page also works on a phone:

<img src="./docs/phone.png" alt="Weight, Macros, Salary and Mastery pages on a phone" width="100%">

## Features

| Page | What you get |
| --- | --- |
| **Weight** | Daily weigh-ins with 7, 30 and 90-day averages, a goal with an estimated date, and your maintenance calories |
| **Macros** | Calories, protein, carbs, fat and fiber per day, with a goal line for each |
| **Workouts** | Strength training calendar, streaks, and sessions by weekday, week and month |
| **Investments** | Interactive Brokers and XTB positions, returns, trades and cash flows, plus a Monte Carlo projection |
| **Wallet** | Bank transactions sorted into categories, cash flow, top spending and recurring payments |
| **Salary** | A monthly budget split by percentage, with expenses logged against each category |
| **Mastery** | Hours logged per activity, with ranks, streaks and a goal in hours |

## Quick start

You need [Docker](https://docs.docker.com/get-docker/) with Compose, and Node.js for the `npm` shortcuts.

```bash
git clone https://github.com/tudormatei/personal-dashboard
cd personal-dashboard
cp .env.dev .env
npm run build
```

Fill in `.env` before the last step (see below), then open `http://localhost`.

### Configuration

| Variable | Needed for | Description |
| --- | --- | --- |
| `FLEX_TOKEN` | Investments | Interactive Brokers Flex Web Service token |
| `QUERY_ID` | Investments | ID of your Flex Query |
| `DEFAULT_SALARY` | Salary | Salary used for your first budget. Must be a number |
| `DEFAULT_CURRENCY` | Salary | Currency used for your first budget, such as `EUR` |
| `TZ` | Optional | Your time zone. Defaults to `Europe/Amsterdam` |

### Who can open it

There is no login. The production server only accepts requests from the machine itself and from [Tailscale](https://tailscale.com) devices, and refuses everything else. To change that, edit the `allow` rules in `nginx.prod.conf`. Don't put it on the public internet as it is.

## Importing data

Drop files on the **Upload** page. It also shows which dates you have already imported.

| Source | File | Importing again |
| --- | --- | --- |
| Apple Health | `export.zip` or `export.xml` | Replaces all earlier health data |
| ING | `.xls` or `.xlsx` for RON, `.csv` for EUR | Adds new transactions and skips duplicates |
| Revolut | `.csv` statement, RON or EUR | Adds new transactions and skips duplicates |
| XTB | `.zip` or `.xlsx` account report, in English | Adds new operations and skips duplicates |

**Apple Health:** on your iPhone, open Health, tap your profile picture, then **Export All Health Data**.

**XTB:** in the app, open History, tap the arrow in the top right corner, then **Select New Report**. Pick the longest period the first time. Prices come from Yahoo Finance, which only sees the ticker symbols and dates.

**Exchange rates:** RON statements and the investments overview are converted to EUR with the daily European Central Bank rates from [Frankfurter](https://frankfurter.dev), a free service that needs no key. It only sees the currencies and dates.

**Interactive Brokers:** there is nothing to upload. Create an Activity Flex Query with these sections, then put its ID and your token in `.env`:

- Open Positions
- Cash Report
- Statement of Funds
- Trades
- Cash Transactions
- Net Asset Value (NAV) in Base

Goals, budgets and practice hours are entered in the app itself.

### Backups

Everything you import or enter is in `backend/app/db/db.sqlite3`. Copy that file somewhere safe, and put it back to restore.

## Development

```bash
npm run dev
```

This starts the backend and frontend with live reload at `http://localhost`.

| Part | Built with |
| --- | --- |
| Backend | FastAPI, pandas, NumPy, SQLite |
| Frontend | React, TypeScript, Vite, Emotion, Recharts |
| Server | nginx, Docker Compose |

Run the backend tests:

```bash
cd backend
pip install -r requirements.txt
python -m unittest
```

Check the frontend:

```bash
cd frontend
npm install
npm run lint
npm run build
```

The frontend's API types are generated from the backend. After changing a backend schema, run `npm run sync` in `frontend/` while the dev server is up.

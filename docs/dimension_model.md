# Dimension Model Blueprint

Project: ai-fpa-lab (AI-assisted, human-in-the-loop FP&A platform on ERPNext)
Status: design approved, Part 1 of 2. All data is synthetic.

## 1. Purpose

This document records the design decisions for the synthetic dataset that will be loaded into an ERPNext sandbox and read back through its API. The same dataset serves two projects: ai-forecast-engine (driver-based forecasting) and ai-board-deck (CFO reporting pack). Part 1 covers structure. Part 2 covers projects, accounts, people and journals.

## 2. Fictional company

Meridian Group is a mid-sized industrial group that makes physical products and sells advisory services. It has three business units, three regions and six operating legal entities. The group reporting currency is USD. All names, people and figures are fictional.

## 3. Timeline and fiscal calendar

The fiscal year runs from 1 April to 31 March and is labelled by its end year (FY2026-27 is short form FY27).

| Data set | Covers | Months |
|---|---|---|
| Historical actuals | Apr 2022 to Mar 2026 | 48 |
| Current-year actuals | Apr 2026 to Oct 2026 | 7 |
| Budget | FY2025-26 and FY2026-27 | 12 each |
| Forecast | Fcst 7+5 Oct-26: 7 actual months plus Nov 2026 to Mar 2027 | 7 + 5 |
| Next budget baseline | FY2027-28 calendar and FX rates prepared | 12 |

| Fiscal period | Calendar months | Quarter | Half |
|---|---|---|---|
| P1 to P3 | Apr, May, Jun | Q1 | H1 |
| P4 to P6 | Jul, Aug, Sep | Q2 | H1 |
| P7 to P9 | Oct, Nov, Dec | Q3 | H2 |
| P10 to P12 | Jan, Feb, Mar | Q4 | H2 |

Every record carries the calendar date, fiscal year, fiscal period and quarter.

## 4. Legal entities

| Company code | Abbr | Legal entity | Country | Region | Currency |
|---|---|---|---|---|---|
| 9000 | MGC | Meridian Group (Consolidated) | n/a | Group | USD |
| 1000 | MUK | Meridian Industries UK Ltd | United Kingdom | EMEA | GBP |
| 1100 | MDE | Meridian Industries GmbH | Germany | EMEA | EUR |
| 2000 | MSG | Meridian Asia Pacific Pte Ltd | Singapore | APAC | SGD |
| 2100 | MIN | Meridian India Pvt Ltd | India | APAC | INR |
| 3000 | MUS | Meridian Americas Inc | United States | Americas | USD |
| 3100 | MCA | Meridian Canada Inc | Canada | Americas | CAD |

The first digit of a company code is the region (1 EMEA, 2 APAC, 3 Americas). The parent books no transactions. Ownership is 100% for every entity, so consolidation is full.

## 5. FX rates

Each entity books in its local currency. Every financial record carries local currency, local amount, rate type, rate and USD amount. The FX table holds one row per currency (USD included, at 1.0), rate type and applicable month, from April 2022 to March 2028, with scenario "Base" and source "Synthetic". Rates are quoted as US dollars per one unit of the local currency, so USD amount equals local amount times rate. Not every rate type exists for every month. Average and Closing exist only for actual months (April 2022 to October 2026), because future actual rates are unknown. Budget exists for every month, with one fixed rate per fiscal year set from the prior March closing rate. Forecast exists only for months after October 2026 and holds the last actual closing rate flat. The full table has 1,194 rows.

| Rate type | Used for |
|---|---|
| Average | Translating P&L lines |
| Closing | Translating balance sheet items |
| Budget | Budget and constant-currency comparison |
| Forecast | Forecast months, scenario-driven |

The difference between average-rate P&L and closing-rate balance sheet lands in the currency translation reserve.

## 6. Business units and departments

| BU code | Business unit | Revenue account |
|---|---|---|
| BU-HW | Hardware (Product A) | 4000 |
| BU-CP | Components (Product B) | 4010 |
| BU-AS | Advisory Services | 4100 |

Every entity operates all three business units.

| Dept code | Department | Type |
|---|---|---|
| OPS | Operations | Direct |
| DEL | Advisory Delivery | Direct |
| SAL | Sales | Support |
| MKT | Marketing | Support |
| FIN | Finance | Support |
| HR | Human Resources | Support |
| ADM | Administration | Support |

## 7. Cost centres and allocations

Each entity has 16 cost centres (96 in total) using the code pattern company-department-number, for example 1000-OPS-01. Cost centres are Direct or Support. Salaries in a Direct cost centre post to account 5200 and in a Support cost centre to account 6000. There are 18 profit centres (entity by business unit).

Shared cost centres are spread to profit centres by an allocation key:

| Shared cost | Key |
|---|---|
| Supply Chain and Logistics | Units sold |
| Marketing, Finance, Legal | Revenue share |
| HR and IT | Headcount share |
| Facilities | Floor area share |

Shares are calculated dynamically each month. A human may override them through an approved override record. An override must supply the full set of shares for the source cost centre and period, and the shares must total 100%. Overrides carry a version, period range, reason, proposer and approver, and expire after their end period. The effective share is the approved override if one exists, otherwise the calculated share. Closed actual periods are protected unless a restatement is explicitly approved. AI may propose overrides but never approve them.


## 8. Projects and WBS

| Type code | Project type | Business unit | Billing |
|---|---|---|---|
| CLT | Client advisory engagement | BU-AS | Time and materials, fixed price or retainer |
| IMP | Hardware implementation | BU-HW | Fixed price |
| CPX | Capital project | Shared | Not billed |
| RND | Product development | BU-HW or BU-CP | Not billed |
| INT | Internal initiative | Shared | Not billed |

Codes have three levels: project (P-2000-CLT-0007), phase (P-2000-CLT-0007.02) and task (P-2000-CLT-0007.02.03). In ERPNext the project is a Project record and phases and tasks are a parent and child tree of Tasks.

Project fields: code, name, type, status, company, business unit, cost centre, profit centre, customer, project manager, start and end dates, billing type, currency, budget hours, budget revenue, budget cost, target gross margin and contract value.

Activity types: Consulting, Engineering, Project management and Training are billable. Pre-sales, Internal and Leave and holidays are not billable. Non-billable hours post to dedicated internal project codes so every available hour is accounted for.

Planned volume: about 150 projects over the history, roughly 25 per entity, with about 450 phases and 1,200 tasks.

## 9. Chart of accounts mapping

Three layers: the ERP account in each company, the group account, and the reporting line on the P&L, balance sheet or cash flow. The original 14 account codes are kept unchanged so the original driver formulas stay valid.

| Range | Type | Status |
|---|---|---|
| 1000 to 1999 | Assets | New |
| 2000 to 2999 | Liabilities | New |
| 3000 to 3999 | Equity | New |
| 4000 to 4299 | Income (4000, 4010, 4100, 4200) | Existing |
| 5000 to 5399 | Direct costs (5000, 5100, 5200, 5300) | Existing |
| 6000 to 6599 | Overheads (6000 to 6500) | Existing |
| 7000 to 7999 | Finance, FX and other items | New |
| 8000 to 8999 | Tax | New |

About 45 new accounts are added, including cash and bank, trade and unbilled receivables, inventory, fixed assets and accumulated depreciation, payables, accruals, payroll liabilities, deferred revenue, loans, intercompany accounts, share capital, retained earnings, currency translation reserve, interest, realised and unrealised FX, and current and deferred tax.

Mapping table fields: group account code and name, ERP account name per company, ERPNext root type and account type, account node and category, reporting line and sort order, statement, normal balance, FX rate type (Average for P&L, Closing for balance sheet), cost centre required, project allowed, intercompany flag, linked driver and allocation eligible.

Rules: salary accounts follow cost centre type (Direct to 5200, Support to 6000). The extract applies a sign multiplier so income is positive and costs are negative, as in the original files. Every account maps to exactly one reporting line. The mapped P&L must rebuild the original 14-line structure. A local statutory account layer was considered and deliberately left out for now.

## 10. Employees, rates and pay

The employee master holds identity (synthetic names generated with Faker), organisation (company, region, business unit, department, cost centre, function, line manager), role (grade, title, employment type, FTE %), dates (joining, leaving, last promotion), pay (base salary in local currency, bonus %, benefits %) and rates (standard billable rate and cost rate per hour).

Hourly production staff post to account 5100. Salaried staff in Direct cost centres post to 5200, and in Support cost centres to 6000.

Grades run from G1 to G4. G1 and G2 are mostly billable, G3 partly billable, G4 mostly management. A rate card by grade, country and effective date holds the billable rate, cost rate and salary band, scaled by a country cost index.

Pay variables are held in tables, not hard-coded: annual increment % by country and grade, general inflation % by country and year, bonus % by grade, benefits % by country, and overtime % for hourly staff (paid at 1.5 times).

Defaults: about 400 people at peak, the annual pay review on 1 April, promotions on 1 October, and the Python holidays library for public holidays. Joiners, leavers, promotions and part-timers are included. Salaries are stored in local currency and translated to USD on consolidation.

## 11. Time, utilisation and project metrics

Chain of calculation: contracted hours (working days times 8 times FTE %), then available hours (contracted minus public holidays and approved leave), then hours worked (available plus overtime, minus unrecorded time), then billable and non-billable hours.

| Metric | Definition |
|---|---|
| Billable rate (standard) | Hourly rate from the rate card for the grade |
| Gross rate | Standard billable rate times hours worked, before discounts and write-offs |
| Net rate | Revenue invoiced divided by hours worked, after discounts and write-offs |
| Cost rate | Fully loaded employee cost per hour (salary, bonus, benefits) |
| Gross margin | Revenue minus direct project cost, also shown as % of revenue, before shared cost allocation |
| Fully loaded margin | Gross margin after shared cost allocation |
| Utilisation % | Billable hours divided by available hours |
| Realisation % | Net rate divided by gross rate |
| Project WIP | Work done but not yet invoiced |
| Budget burn | Hours or cost used against project budget |

Timesheet lines hold employee, week ending, project, task, activity type, hours, billable flag, rate and status. Billable teams use weekly lines and other staff use monthly summary lines. A monthly employee fact table (employee by month) feeds headcount, FTE and loaded cost.

## 12. Journals, balance sheet and controls

All ledger data is built from balanced double-entry journals generated by sales invoices, service billing, unbilled work, purchase invoices, payroll, payments, month-end entries (depreciation, accruals, prepayments), capex, and financing and tax.

Added master data: about 60 customers, about 40 suppliers, a fixed asset register, simple inventory items valued at standard cost, and bank accounts and loans per entity. Realistic behaviour includes payment terms that drive receivables and payables, WIP and deferred revenue on fixed-price projects, intercompany recharges and sales that eliminate on consolidation, opening balances on 1 April 2022, and month-end FX revaluation.

The cash flow statement is derived from balance sheet movements using the indirect method. Journals are generated at monthly summary level by entity, account and cost centre, with invoice-level detail for customers, suppliers and projects.

Control tests run after every data generation:
1. Every journal's debits equal its credits.
2. The trial balance sums to zero for each entity and month.
3. Assets equal liabilities plus equity, in local currency and in USD.
4. The P&L rebuilds from drivers within rounding.
5. The cash flow closing balance equals the bank balance.
6. Intercompany balances net to zero on consolidation.

## 13. System boundaries and versioning

| Held in ERPNext (read through the API) | Held in the planning layer |
|---|---|
| Companies, currencies, fiscal years | Forecast versions, for example Fcst 7+5 Oct-26 |
| Chart of accounts and mappings (custom fields) | Assumptions and driver methods |
| Departments, cost centres, projects, tasks | Allocation override records and approval log |
| GL actuals and budgets | AI proposals, commentary and audit trail |
| Employees, timesheets, rates | Scenario definitions |

Every record carries a version and a scenario so base, upside and downside can sit side by side. Drivers are kept separate from GL amounts so any future model, including the FY2027-28 budget, reuses them. AI output is always a proposal. Only a named person can approve, and every decision is logged.
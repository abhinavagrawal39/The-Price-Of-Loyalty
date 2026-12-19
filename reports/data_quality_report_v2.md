# V2 data quality audit

The baseline audit and original detailed season tables are retained in [baseline audit](baseline_audit.md) and [original quality report](data_quality_report.md). The revised coverage, distributions and sample counts are in [feasibility report](feasibility_report.md). The independent comparison of every fixture and home basis is in [matching audit](../data/processed/fixture_matching_audit.csv).

The master preserves all 684 unique fixtures and 1368 team appearances. There are 892 attendance claims. All original claims, including the three one-day-off 2024–25 playoff table rows, remain traceable. 5 fixtures have blank attendance. Two closed events retain zero. No washout is assigned a zero from its result alone. [Conflict decisions and missing gates](../data/processed/attendance_conflicts.csv).

No gate | Home | Away | Ground
--- | --- | --- | ---
2023-12-09 | Adelaide Strikers | Brisbane Heat | Adelaide Oval
2024-01-01 | Brisbane Heat | Sydney Sixers | Gabba
2024-01-17 | Sydney Thunder | Melbourne Renegades | Sydney Showground Stadium
2025-01-03 | Sydney Sixers | Brisbane Heat | Coffs Harbour International Stadium
2025-01-08 | Sydney Thunder | Hobart Hurricanes | Sydney Showground Stadium

## Nominal capacity exceptions

Date | Ground | Gate | Nominal capacity | Ratio
--- | --- | --- | --- | ---
2017-12-30 | York Park | 16734 | 15500 | 1.08
2023-12-30 | Sydney Showground Stadium | 22102 | 22000 | 1.005
2024-01-03 | Coffs Harbour International Stadium | 10372 | 10000 | 1.037

The Tasmania and NSW annual reports independently support the York Park and Coffs gates. In Launceston, the association reports separate men's and women's counts. At Coffs Harbour the operator had previously described a sold-out crowd over 10,000. The available capacity evidence is season nominal; no event seating plan explains the precise differences. The Sydney Showground denominator also lacks event-specific verification. Above-one values are retained for audit and excluded from S3 and S4. [Tasmania report](https://read.e-brochures.com.au/crickettasmania/annual-report-2018/Cricket-Tasmania-Annual-Report.pdf#page=10), [NSW report](https://resources.cricket-nsw.pulselive.com/cricket-nsw/document/2024/09/22/1da72bf5-fc91-4f74-9abf-6bacda8b6d4c/63306-CNSW-ANNUAL-REPORT-2023_24_v7_Web-1-.pdf#page=24).

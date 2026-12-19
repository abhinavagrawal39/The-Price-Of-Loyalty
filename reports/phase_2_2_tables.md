# Phase 2.2 descriptive tables

Counts refer to fixture rows unless labelled otherwise.

## S1 distributions

Field | N | Mean | SD | Min | P5 | P25 | Median | P75 | P95 | Max
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Attendance | 355 | 21936.3606 | 10594.9769 | 4101 | 8019.6 | 13499.5 | 20457 | 28609 | 41890.9 | 68124
ln attendance | 355 | 9.8713 | 0.5196 | 8.319 | 8.9896 | 9.5104 | 9.9261 | 10.2615 | 10.6428 | 11.1291
Previous p, wins | 172 | 0.5252 | 0.1133 | 0.2193 | 0.3321 | 0.4565 | 0.528 | 0.604 | 0.702 | 0.8132
Previous p, losses | 183 | 0.4815 | 0.1089 | 0.1868 | 0.2623 | 0.4156 | 0.4813 | 0.5473 | 0.6579 | 0.7622
home_days_since_previous_fixture | 355 | 4.0028 | 1.8188 | 2 | 2 | 3 | 4 | 5 | 8 | 11
season_elapsed_days | 355 | 22.3437 | 10.9818 | 2 | 5 | 13.5 | 22 | 31 | 40 | 53

## Fixture controls and coverage

Field | Level | S1
--- | --- | ---
venue_id | adelaide-oval | 47
venue_id | bellerive-oval | 42
venue_id | docklands-stadium | 44
venue_id | gabba | 44
venue_id | kardinia-park | 6
venue_id | melbourne-cricket-ground | 42
venue_id | perth-stadium | 32
venue_id | stadium-australia | 12
venue_id | sydney-cricket-ground | 39
venue_id | sydney-showground-stadium | 27
venue_id | waca-ground | 16
venue_id | york-park | 4
home_team | Adelaide Strikers | 47
home_team | Brisbane Heat | 44
home_team | Hobart Hurricanes | 46
home_team | Melbourne Renegades | 50
home_team | Melbourne Stars | 42
home_team | Perth Scorchers | 48
home_team | Sydney Sixers | 39
home_team | Sydney Thunder | 39
away_team | Adelaide Strikers | 45
away_team | Brisbane Heat | 42
away_team | Hobart Hurricanes | 49
away_team | Melbourne Renegades | 39
away_team | Melbourne Stars | 46
away_team | Perth Scorchers | 49
away_team | Sydney Sixers | 48
away_team | Sydney Thunder | 37
rivalry | 0 | 325
rivalry | 1 | 30
weekend | 0 | 244
weekend | 1 | 111
public_holiday | 0 | 312
public_holiday | 1 | 43

## Matched optional samples

Control | Available | Missing
--- | --- | ---
capacity_value | 229 | 126
occupancy_rate | 229 | 126
school_holiday | 268 | 87
start_hour_group | 111 | 244
tmin_c | 332 | 23
tmax_c | 331 | 24
rainfall_mm | 325 | 30

## Probability support

Interval | Prior wins | Prior losses
--- | --- | ---
[0, 0.25) | 2 | 6
[0.25, 0.35) | 10 | 12
[0.35, 0.45) | 28 | 47
[0.45, 0.55) | 64 | 73
[0.55, 0.65) | 44 | 34
[0.65, 0.75) | 21 | 9
[0.75, 1.0] | 3 | 2

## Common ranges and local support

Club | Distinct p | W | L | Common min | Common max | 0.35 ± .025 W/L | 0.50 ± .025 W/L | 0.65 ± .025 W/L
--- | --- | --- | --- | --- | --- | --- | --- | ---
All | 347 | 172 | 183 | 0.2193 | 0.7622 | 11/8 | 28/36 | 13/10
Adelaide Strikers | 47 | 19 | 28 | 0.2285 | 0.6404 | 2/2 | 3/5 | 1/0
Brisbane Heat | 44 | 21 | 23 | 0.3143 | 0.6694 | 2/1 | 3/4 | 1/2
Hobart Hurricanes | 46 | 23 | 23 | 0.284 | 0.61 | 1/0 | 8/3 | 1/0
Melbourne Renegades | 50 | 19 | 31 | 0.2393 | 0.6408 | 2/2 | 3/6 | 1/0
Melbourne Stars | 42 | 24 | 18 | 0.2892 | 0.6587 | 0/0 | 3/5 | 0/2
Perth Scorchers | 48 | 29 | 19 | 0.5 | 0.7621 | 0/0 | 3/3 | 6/6
Sydney Sixers | 39 | 25 | 14 | 0.4397 | 0.7272 | 0/1 | 3/4 | 3/0
Sydney Thunder | 38 | 12 | 27 | 0.2767 | 0.5249 | 4/2 | 2/6 | 0/0

M3 raw / standardized 2-norm condition numbers: 576.52 / 6.74. Reduced rank: 36.

## Attendance endpoints

Date | Fixture | Home | Visitors | Gate | Gate evidence
--- | --- | --- | --- | --- | ---
2012-12-20 | 571243 | Sydney Thunder | Adelaide Strikers | 4101 | [source](https://en.wikipedia.org/w/index.php?title=2012%E2%80%9313_Big_Bash_League_season&oldid=1389309043#mwXQ)
2012-12-12 | 571236 | Perth Scorchers | Melbourne Stars | 4329 | [source](https://en.wikipedia.org/w/index.php?title=2012%E2%80%9313_Big_Bash_League_season&oldid=1389309043#mwTw)
2020-01-04 | 1195594 | Melbourne Stars | Melbourne Renegades | 54478 | [source](https://en.wikipedia.org/w/index.php?title=2019%E2%80%9320_Big_Bash_League_season&oldid=1388533559#mwAc8)
2026-01-04 | 1493259 | Melbourne Stars | Melbourne Renegades | 68124 | [source](https://www.cricket.com.au/news/4427962/record-single-day-attendance-for-big-bash-leagues)

## Form coverage

Condition | All | Decisive
--- | --- | ---
early | 195 | 190
club opener | 75 | 71
missing either mean | 80 | 76
both windows full | 358 | 347

## Form window sizes

Prior completed fixtures | Home rows | Away rows
--- | --- | ---
0 | 63 | 62
1 | 66 | 57
2 | 54 | 68
3 | 65 | 55
4 | 58 | 66
5 | 378 | 376

Home observed five-game mean score: N=621, range 0 to 1, median 0.5.

Away observed five-game mean score: N=622, range 0 to 1, median 0.5.

## Season inventory

Season | Fixtures | Accepted gate | S1 | Decisive | Home wins
--- | --- | --- | --- | --- | ---
2011-12 | 31 | 31 | 20 | 31 | 16
2012-13 | 35 | 35 | 21 | 35 | 15
2013-14 | 35 | 35 | 25 | 33 | 16
2014-15 | 35 | 35 | 25 | 33 | 16
2015-16 | 35 | 35 | 19 | 35 | 15
2016-17 | 35 | 35 | 16 | 34 | 13
2017-18 | 43 | 43 | 17 | 43 | 25
2018-19 | 59 | 59 | 32 | 58 | 34
2019-20 | 61 | 61 | 43 | 58 | 27
2020-21 | 61 | 61 | 0 | 60 | 43
2021-22 | 61 | 61 | 0 | 60 | 33
2022-23 | 61 | 61 | 46 | 60 | 39
2023-24 | 44 | 41 | 28 | 39 | 21
2024-25 | 44 | 42 | 32 | 41 | 27
2025-26 | 44 | 44 | 31 | 43 | 24

## Forward folds

Train | Train N | Validate | Val N | Evaluate | Eval N | S1 linked | Train rank / 4
--- | --- | --- | --- | --- | --- | --- | ---
2013-14 to 2013-14 | 33 | 2014-15 | 33 | 2015-16 | 35 | 19 | 4
2013-14 to 2014-15 | 66 | 2015-16 | 35 | 2016-17 | 34 | 16 | 4
2013-14 to 2015-16 | 101 | 2016-17 | 34 | 2017-18 | 43 | 17 | 4
2013-14 to 2016-17 | 135 | 2017-18 | 43 | 2018-19 | 58 | 32 | 4
2013-14 to 2017-18 | 178 | 2018-19 | 58 | 2019-20 | 58 | 43 | 4
2013-14 to 2018-19 | 236 | 2019-20 | 58 | 2020-21 | 60 | 0 | 4
2013-14 to 2019-20 | 294 | 2020-21 | 60 | 2021-22 | 60 | 0 | 4
2013-14 to 2020-21 | 354 | 2021-22 | 60 | 2022-23 | 60 | 46 | 4
2013-14 to 2021-22 | 414 | 2022-23 | 60 | 2023-24 | 39 | 28 | 4
2013-14 to 2022-23 | 474 | 2023-24 | 39 | 2024-25 | 41 | 32 | 4
2013-14 to 2023-24 | 513 | 2024-25 | 41 | 2025-26 | 43 | 31 | 4

## Released expectations

Field | N | Mean | SD | Min | P5 | P25 | Median | P75 | P95 | Max
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
home_elo_difference_legacy | 684 | 0.4587 | 80.0809 | -229.8372 | -134.8736 | -49.7925 | 0 | 50.0806 | 133.9109 | 255.5309
home_win_probability_legacy | 684 | 0.5007 | 0.1093 | 0.2103 | 0.3151 | 0.4288 | 0.5 | 0.5716 | 0.6837 | 0.8132
home_win_probability_candidate | 684 | 0.5431 | 0.0992 | 0.2647 | 0.3718 | 0.4815 | 0.5477 | 0.6111 | 0.709 | 0.8179
legacy team rating | 1368 | 1502.6671 | 54.4502 | 1364.9648 | 1412.5268 | 1469.2836 | 1499.1446 | 1534.1442 | 1602.8079 | 1662.2553
candidate team rating | 1368 | 1502.8718 | 49.3852 | 1359.6895 | 1421.5881 | 1470.4652 | 1500 | 1535.053 | 1589.8365 | 1646.2453

## Absolute offseason rating change

Series | Team transitions | Mean points | Max points
--- | --- | --- | ---
legacy | 112 | 0 | 0
candidate | 112 | 6.2389 | 22.0089

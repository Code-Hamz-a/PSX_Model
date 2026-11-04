# Data Quality Report

- Date range: **2014-01-01 to 2026-11-03**
- Sessions: **3165**, rows: **1,167,934**
- Symbols: **1118** total, **510** active, **608** delisted/suspended
- Rows with no trade (volume 0): **12,777**
- Bad price prints blanked: **5**
- Rows without a usable daily return (`valid_return = False`): **5,943**

## Coverage per year
Fewer than ~245 sessions in a year means some PSX files are missing.

|   year |   sessions |   symbols |   rows |
|-------:|-----------:|----------:|-------:|
|   2014 |        246 |       522 |  89574 |
|   2015 |        245 |       524 |  85835 |
|   2016 |        240 |       516 |  84921 |
|   2017 |        249 |       512 |  89295 |
|   2018 |        245 |       497 |  81445 |
|   2019 |        247 |       483 |  75983 |
|   2020 |        251 |       477 |  84722 |
|   2021 |        246 |       740 |  91044 |
|   2022 |        248 |       515 |  84478 |
|   2023 |        244 |       489 |  82029 |
|   2024 |        246 |       521 | 100755 |
|   2025 |        250 |       517 | 116439 |
|   2026 |        208 |       537 | 101414 |

## Corporate actions detected
`marked` = XD/XB/XR on the ex-date, `unmarked` = LDCP gap without marker (splits etc.),
`consolidation` = whole-number increase (2x, 10x); all three are applied.
`suspicious` = implausible factor (not applied; the return that day is marked invalid).

| event         |   count |
|:--------------|--------:|
| marked        |    4713 |
| unmarked      |     116 |
| suspicious    |      18 |
| consolidation |       6 |

## Sessions after a missing PSX file (15 dates)
The PSX file for the session before each of these dates does not exist.

2015-05-20, 2015-05-27, 2015-06-12, 2015-12-22, 2016-01-05, 2016-01-11, 2016-02-29, 2016-04-14, 2016-08-26, 2016-08-31, 2016-09-19, 2016-09-26, 2018-07-20, 2021-02-10, 2023-05-19

## Close outside the day's high-low range (18,706 traded rows, 1.6%)
Probably how PSX computes the official closing price (not verified). Kept as-is.
Candlestick features should not assume low <= close <= high.

| date                |   symbol |   open |   high |   low |   close |
|:--------------------|---------:|-------:|-------:|------:|--------:|
| 2024-06-04 00:00:00 |      786 |   5.11 |   5.39 |  5.11 |    5.5  |
| 2024-06-10 00:00:00 |      786 |   5.03 |   5.2  |  5.03 |    5.21 |
| 2024-06-25 00:00:00 |      786 |   5.07 |   5.07 |  5.07 |    5.2  |
| 2024-09-04 00:00:00 |      786 |   5.77 |   6    |  5.77 |    5.75 |
| 2024-09-10 00:00:00 |      786 |   5.55 |   6.31 |  5.55 |    6.46 |
| 2024-09-25 00:00:00 |      786 |   5.62 |   6.18 |  5.62 |    6.19 |
| 2024-10-10 00:00:00 |      786 |   6.19 |   6.19 |  6.1  |    6    |
| 2025-02-25 00:00:00 |      786 |   8.32 |   9    |  8.32 |    9.29 |
| 2025-03-03 00:00:00 |      786 |   8.2  |   8.79 |  8.2  |    8.99 |
| 2025-03-12 00:00:00 |      786 |   9.1  |   9.1  |  8.67 |    9.28 |

## Extreme adjusted daily returns > 11% (19 rows)
Only rows with `valid_return = True`. Above the circuit breaker, so review before
training (ETFs and post-split sessions are common here).

| date                | symbol   |   prev_close |   ldcp |   close |   adj_return | adj_event   |
|:--------------------|:---------|-------------:|-------:|--------:|-------------:|:------------|
| 2023-11-23 00:00:00 | NBPGETF  |        10.86 |  10.86 |   13.06 |     0.202578 |             |
| 2025-04-23 00:00:00 | NITGETF  |        24.52 |  24.52 |   29.36 |     0.19739  |             |
| 2025-12-29 00:00:00 | TSBL     |        39.58 |   3.96 |    3.36 |    -0.151515 | unmarked    |
| 2023-12-01 00:00:00 | JSGBETF  |        11.75 |  11.75 |   13.53 |     0.151489 |             |
| 2014-04-17 00:00:00 | AMBL     |        11.76 |   6.84 |    7.84 |     0.146199 | marked      |
| 2025-11-17 00:00:00 | BECO     |        71.41 |   7.14 |    8.14 |     0.140056 | unmarked    |
| 2026-06-24 00:00:00 | MZNPETF  |        22.94 |  19.44 |   22.05 |     0.134259 | marked      |
| 2016-09-29 00:00:00 | DSL      |        18.59 |   7.51 |    8.51 |     0.133156 | marked      |
| 2024-05-14 00:00:00 | ACIETF   |        10.32 |  10.32 |   11.63 |     0.126938 |             |
| 2025-05-08 00:00:00 | NBPGETF  |        23.26 |  23.26 |   20.38 |    -0.123818 |             |
| 2025-01-17 00:00:00 | JSGBETF  |        22.52 |  22.52 |   19.77 |    -0.122114 |             |
| 2026-08-24 00:00:00 | MIIETF   |        16.66 |  16.66 |   18.68 |     0.121248 |             |
| 2025-05-13 00:00:00 | MIIETF   |        13.82 |  13.82 |   15.47 |     0.119392 |             |
| 2024-09-06 00:00:00 | JSGBETF  |        14.7  |  14.7  |   16.43 |     0.117687 |             |
| 2025-04-08 00:00:00 | NBPGETF  |        26.18 |  26.18 |   23.1  |    -0.117647 |             |
| 2024-06-20 00:00:00 | JSGBETF  |        16.6  |  16.6  |   18.55 |     0.11747  |             |
| 2024-11-26 00:00:00 | MIIETF   |        13.7  |  13.7  |   12.11 |    -0.116058 |             |
| 2024-08-12 00:00:00 | JSMFETF  |        17.5  |  17.5  |   15.53 |    -0.112571 |             |
| 2024-12-04 00:00:00 | NBPGETF  |        18.45 |  18.45 |   20.51 |     0.111653 |             |

## Active symbols per sector

| sector                                   |   active_symbols |
|:-----------------------------------------|-----------------:|
| Textile Spinning                         |               44 |
| Textile Composite                        |               38 |
| Inv. Banks / Inv. Cos. / Securities Cos. |               35 |
| Insurance                                |               31 |
| Sugar & Allied Industries                |               28 |
| Chemical                                 |               27 |
| Food & Personal Care Products            |               27 |
| Technology & Communication               |               22 |
| Modarabas                                |               20 |
| Commercial Banks                         |               19 |
| Miscellaneous                            |               19 |
| Cement                                   |               19 |
| Engineering                              |               18 |
| Power Generation & Distribution          |               18 |
| Pharmaceuticals                          |               15 |
| Automobile Parts & Accessories           |               12 |
| Paper, Board & Packaging                 |               11 |
| Oil & Gas Marketing Companies            |               10 |
| Automobile Assembler                     |               10 |
| Exchange Traded Funds                    |                9 |
| Glass & Ceramics                         |                8 |
| Cable & Electrical Goods                 |                7 |
| Real Estate Investment Trust             |                7 |
| Textile Weaving                          |                6 |
| Property                                 |                6 |
| Leather & Tanneries                      |                6 |
| Transport                                |                6 |
| Synthetic & Rayon                        |                5 |
| Fertilizer                               |                5 |
| Textile Apparel & Knitwear               |                4 |
| Refinery                                 |                4 |
| Oil & Gas Exploration Companies          |                4 |
| Close-End Mutual Fund                    |                3 |
| Leasing Companies                        |                2 |
| Tobacco                                  |                2 |
| Vanaspati & Allied Industries            |                2 |
| Woollen                                  |                1 |

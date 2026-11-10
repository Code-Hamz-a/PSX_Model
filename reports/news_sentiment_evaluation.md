# News headline sentiment: word list vs FinBERT

Generated 2026-11-08 23:53. 120 randomly drawn headlines from data/processed/news.parquet, labelled by hand (Positive / Neutral / Negative towards the subject of the headline; labelled by: assistant (Claude), by reading the headline; sentiment towards the subject of the headline). Rule fixed before the evaluation: FinBERT replaces the word list if its macro-F1 is at least 0.05 higher.

Labels: {'Positive': 47, 'Neutral': 38, 'Negative': 35}

|           |   macro_f1 |   accuracy |
|:----------|-----------:|-----------:|
| word list |      0.655 |      0.667 |
| FinBERT   |      0.655 |      0.658 |

**Macro-F1 gain: -0.000. Decision: keep the word list.**

## word list: confusion matrix

|               |   pred Positive |   pred Neutral |   pred Negative |
|:--------------|----------------:|---------------:|----------------:|
| true Positive |              33 |             13 |               1 |
| true Neutral  |               5 |             32 |               1 |
| true Negative |               4 |             16 |              15 |

## FinBERT: confusion matrix

|               |   pred Positive |   pred Neutral |   pred Negative |
|:--------------|----------------:|---------------:|----------------:|
| true Positive |              33 |              5 |               9 |
| true Neutral  |              13 |             20 |               5 |
| true Negative |               5 |              4 |              26 |

## Headlines where a method disagrees with the label

| title                                                                                                         | label    | word_list   | finbert   |
|:--------------------------------------------------------------------------------------------------------------|:---------|:------------|:----------|
| Pakistan becomes chair of G-24 bloc of developing nations, reaffirms pledge to fairer global financial system | Neutral  | Neutral     | Positive  |
| Is economic strain pushing middle-class families to the brink?                                                | Negative | Neutral     | Negative  |
| Palm hits four-month low on expectations of record October stocks                                             | Negative | Positive    | Negative  |
| PM approves final draft of auto policy; focus on localisation, EVs, and consumer protection                   | Neutral  | Positive    | Neutral   |
| Vietnam raises $619 million in government bond auction, bourse filing says                                    | Neutral  | Neutral     | Positive  |
| Kiwi dollar holds steady ahead of RBNZ, Aussie awaits inflation test                                          | Neutral  | Neutral     | Positive  |
| PSX extends recovery for third straight session                                                               | Positive | Positive    | Negative  |
| Pakistan inflation reading projected in range of 9.5-10.5% for October 2026                                   | Negative | Neutral     | Neutral   |
| Japan's Nikkei edges lower as tech sector weighs, energy shares rise                                          | Negative | Neutral     | Negative  |
| World Bank rates progress on KP hydropower, renewable energy project 'moderately unsatisfactory'              | Negative | Neutral     | Negative  |
| IEA's Birol does not expect energy markets to return to pre-war levels in 2027                                | Negative | Neutral     | Neutral   |
| Thai baht/US dollar steady on Tuesday                                                                         | Neutral  | Neutral     | Positive  |
| Pakistan seeks investment from US in oil refinery upgradation projects                                        | Neutral  | Neutral     | Positive  |
| Global commodity prices to surge 23pc in 2026, warns World Bank                                               | Negative | Positive    | Positive  |
| Stocks, dollar slide after some early wins for Democrats in US midterm election                               | Negative | Neutral     | Negative  |
| Consumer staple, financial stocks lift Sri Lankan shares                                                      | Positive | Neutral     | Positive  |
| Karachi Industrial Park approved as federal Special Economic Zone                                             | Positive | Positive    | Neutral   |
| Indian stocks post longest winning streak in nearly 5 months on FPI inflow hopes                              | Positive | Neutral     | Positive  |
| Currency markets subdued ahead of pivotal central bank week                                                   | Neutral  | Neutral     | Negative  |
| Singapore Airlines to splash $1.6 billion on luxury long-haul cabins as rivals up their game                  | Neutral  | Neutral     | Positive  |
| Indian rupee nudges higher, forward premiums dip with focus on US midterm, oil moves                          | Positive | Positive    | Negative  |
| Talks on investment treaty with Canada make progress                                                          | Positive | Neutral     | Neutral   |
| SBP hikes policy rate to 12% on inflation, energy price concerns                                              | Negative | Negative    | Neutral   |
| Indian shares snap losing run as investors assess earnings                                                    | Positive | Neutral     | Negative  |
| World food prices dip in October, but remain higher than a year ago                                           | Neutral  | Positive    | Negative  |
| Imported wheat fails to cut flour prices                                                                      | Negative | Neutral     | Negative  |
| NEPRA approves Rs2.3673 per unit FCA for September                                                            | Neutral  | Positive    | Positive  |
| ECC approves Rs275bn for water projects, Rs84bn for armed forces                                              | Neutral  | Positive    | Positive  |
| 'Pakistan’s battery storage imports hit 4.5GW in first six months of 2026'                                    | Neutral  | Neutral     | Positive  |
| London copper eases on rising LME stocks, demand worries                                                      | Negative | Positive    | Positive  |
| Most Gulf bourses rebound on Iran diplomacy hopes; Egypt falls ahead of Saudi defence vote                    | Positive | Neutral     | Negative  |
| Pakistan Petroleum Ltd earns Rs99bn profit, makes 11 discoveries                                              | Positive | Positive    | Neutral   |
| Fertiliser curbs hit sowing in Khyber Pakhtunkhwa                                                             | Negative | Neutral     | Negative  |
| Refinery audit could cut fuel prices by Rs40-50 per litre, say petroleum dealers                              | Neutral  | Neutral     | Negative  |
| Gold eases ahead of US midterm elections                                                                      | Negative | Positive    | Positive  |
| US-backed consortium proposes $4.4bn LNG project for Pakistan                                                 | Positive | Neutral     | Neutral   |
| High-speed diesel price crosses Rs400 with Re0.85 increase; no change in petrol rate                          | Negative | Neutral     | Positive  |
| Students across country to get 500,000 Chromebooks over 2 years, announces PM Shehbaz                         | Neutral  | Neutral     | Positive  |
| Most Gulf bourses advance as Saudi defence pact countries push for peace                                      | Positive | Neutral     | Positive  |
| Rising interest payments, uplift spending strained Pakistan's fiscal position in early FY27: ministry         | Negative | Neutral     | Negative  |
| Pakistan offers tax-free oil storage facilities to KSA                                                        | Neutral  | Neutral     | Positive  |
| Indian rupee posts best month in eight on RBI measures to curb dollar demand                                  | Positive | Neutral     | Positive  |
| BOJ debated need for more rate hikes, scope for faster moves, September minutes show                          | Neutral  | Negative    | Neutral   |
| Binance reveals hackers used fake job interviews, malicious code in $6.3bn heist                              | Negative | Neutral     | Negative  |
| Govt moves to revive Small and Medium Enterprises Development Authority                                       | Neutral  | Neutral     | Positive  |
| Miners lift Australian shares ahead of inflation data                                                         | Positive | Neutral     | Negative  |
| PSX: KSE-100 accumulates nearly 4,000 points as investors bet on US midterms, Iran talks                      | Positive | Neutral     | Neutral   |
| Indian shares fall as oil rise weighs; Jio lists at 21.4% premium                                             | Negative | Neutral     | Negative  |
| PM directs cancellation of petrol pump licences over failure to facilitate fuel subsidy beneficiaries         | Neutral  | Neutral     | Negative  |
| Australian shares slip as bank losses outweigh mining gains                                                   | Negative | Neutral     | Negative  |
| Petrol price slashed by Rs9.41 per litre, high-speed diesel by Rs5.56                                         | Positive | Neutral     | Negative  |
| Aurangzeb rules out consumption-led growth, says tariff reforms will continue                                 | Neutral  | Positive    | Positive  |
| Oil prices stay near six-month highs                                                                          | Neutral  | Neutral     | Negative  |
| Govt increases diesel price by Rs2.16, petrol by Rs1.54 per litre                                             | Negative | Neutral     | Positive  |
| Govt cuts petrol price by Rs5.45, diesel's by Rs3.68 per litre                                                | Positive | Negative    | Negative  |
| Copper stumbles as risk-off sentiment ahead of US elections weighs                                            | Negative | Neutral     | Negative  |
| Gold firms on softer oil prices, US midterm results awaited                                                   | Positive | Neutral     | Negative  |
| Pakistan's trade gap with Gulf partners narrows                                                               | Positive | Neutral     | Negative  |
| Central bank raises policy rate by 50 basis points to 12pc                                                    | Negative | Neutral     | Neutral   |

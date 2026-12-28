# FinBERT fine-tuned on our headline labels

Generated 2026-12-28 16:25. 460 headlines labelled by Hamza Arif for Pakistan's economy / PSX, by his own judgement (first-pass labels kept after review). Settings and pass rule fixed in configs/data.yaml (news.sentiment.finetune) before the run.

Labels: {'Neutral': 253, 'Negative': 130, 'Positive': 77}

Settings: base ProsusAI/finbert, 5 folds (StratifiedGroupKFold, seed 42), 5 epochs, lr 2e-05, batch 16, max length 64, weight decay 0.01, warm-up 0.1, class weights balanced.

## Result (every headline scored by a model that did not see it)

|                           |   macro_f1 |   accuracy |
|:--------------------------|-----------:|-----------:|
| Word list (news page now) |      0.581 |      0.611 |
| FinBERT as-is             |      0.527 |      0.528 |
| FinBERT fine-tuned        |      0.623 |      0.652 |

Macro-F1 per fold:

|                           |   fold 0 |   fold 1 |   fold 2 |   fold 3 |   fold 4 |
|:--------------------------|---------:|---------:|---------:|---------:|---------:|
| Word list (news page now) |    0.623 |    0.478 |    0.557 |    0.627 |    0.583 |
| FinBERT as-is             |    0.514 |    0.458 |    0.566 |    0.535 |    0.535 |
| FinBERT fine-tuned        |    0.592 |    0.550 |    0.667 |    0.621 |    0.660 |

Pass rule: fine-tuned macro-F1 at least 0.05 above the word list, and higher in at least 4 of 5 folds.

**Gain +0.042; better in 3 of 5 folds. Decision: not passed: the news page keeps the word list.**

## Word list (news page now): confusion matrix

|               |   pred Positive |   pred Neutral |   pred Negative |
|:--------------|----------------:|---------------:|----------------:|
| true Positive |              53 |             22 |               2 |
| true Neutral  |              64 |            169 |              20 |
| true Negative |              15 |             56 |              59 |

## FinBERT as-is: confusion matrix

|               |   pred Positive |   pred Neutral |   pred Negative |
|:--------------|----------------:|---------------:|----------------:|
| true Positive |              59 |              6 |              12 |
| true Neutral  |             102 |             88 |              63 |
| true Negative |              24 |             10 |              96 |

## FinBERT fine-tuned: confusion matrix

|               |   pred Positive |   pred Neutral |   pred Negative |
|:--------------|----------------:|---------------:|----------------:|
| true Positive |              41 |             30 |               6 |
| true Neutral  |              47 |            162 |              44 |
| true Negative |               4 |             29 |              97 |

## Headlines the fine-tuned model got wrong (160)

| title                                                                                               | label    | fine-tuned   | word list   |
|:----------------------------------------------------------------------------------------------------|:---------|:-------------|:------------|
| Indian rupee strengthens past 94/$ as oil slides, foreign inflows return                            | Positive | Negative     | Positive    |
| South African rand slips on stronger dollar, local election vote count advances                     | Neutral  | Negative     | Positive    |
| LPG price twice the official rate in open market amid shortage                                      | Negative | Neutral      | Negative    |
| Gold edges higher after sharp selloff, Fed hike bets weigh                                          | Neutral  | Positive     | Neutral     |
| Most Gulf bourses rebound on Iran diplomacy hopes; Egypt falls ahead of Saudi defence vote          | Negative | Positive     | Neutral     |
| ASEAN countries need up to $7.1 trillion for infrastructure but face funding gap, ADB says          | Positive | Negative     | Neutral     |
| 'Fuel of the poor' LPG soars in Pakistan, forcing rickshaw drivers to cut meals                     | Neutral  | Negative     | Neutral     |
| Indian shares on track for muted open as oil concerns persist, Fed in focus                         | Negative | Neutral      | Negative    |
| Gold price per tola drops Rs6,500 in Pakistan                                                       | Neutral  | Negative     | Negative    |
| Gold price falls by Rs5,100 per tola in Pakistan                                                    | Positive | Negative     | Negative    |
| Indian shares set to open higher as oil hits 2-month low after US Democratic win                    | Neutral  | Positive     | Positive    |
| PSX: KSE-100 settles above 168,000 amid optimism over US-Iran talks                                 | Positive | Neutral      | Positive    |
| Consumer inflation falls to 9.6pc in Oct from 10.3pc in Sept                                        | Positive | Negative     | Negative    |
| FIA can probe ‘wilful default’ after court order                                                    | Negative | Neutral      | Negative    |
| Stocks trade cautiously in Asia, Brent off six-month top                                            | Neutral  | Positive     | Neutral     |
| Pakistan, Qatar explore new avenues for trade, investment cooperation                               | Positive | Neutral      | Neutral     |
| SBP's policy rate hike divides business community                                                   | Neutral  | Negative     | Negative    |
| India rupee's recovery may find fresh legs from equity flows, dollar weakness                       | Negative | Neutral      | Positive    |
| Pakistan Stock Exchange investor base jumps 56%, nears 700,000 in October                           | Neutral  | Positive     | Positive    |
| Weak US dollar lifts wheat, but Black Sea export hopes cap gains                                    | Neutral  | Positive     | Neutral     |
| Asian stocks climb as sliding oil prices buoy sentiment                                             | Neutral  | Positive     | Positive    |
| Yen steady before BOJ, AI jitters drive Treasury rally, weigh on dollar                             | Positive | Neutral      | Positive    |
| Soybeans rebound on bargain buying, US harvest limits upside                                        | Positive | Neutral      | Positive    |
| Imported wheat fails to cut flour prices                                                            | Negative | Neutral      | Neutral     |
| Aramco posts 34.5% rise in third-quarter profit despite attacks                                     | Neutral  | Positive     | Positive    |
| India bonds to continue winning run but debt auction cutoffs to act as key driver                   | Neutral  | Positive     | Neutral     |
| US bonds rally as Democrat sweep seen stalling spending                                             | Positive | Neutral      | Positive    |
| Aluminium falls on higher Chinese exports and hopes for Middle East de-escalation                   | Neutral  | Negative     | Neutral     |
| Copper, industrial metals climb on macro optimism after US midterms                                 | Positive | Neutral      | Positive    |
| IT, earnings, tax-cut hopes power Indian shares to monthly gains                                    | Negative | Positive     | Positive    |
| Tech lifts China, HK shares amid risk-on mood                                                       | Positive | Neutral      | Neutral     |
| Chances that we will witness a significant turnaround in Pakistan's economic fortunes are remote    | Negative | Neutral      | Neutral     |
| Exports post sluggish growth in July-October                                                        | Neutral  | Negative     | Positive    |
| New Zealand dollar nosedives after RBNZ stuns market                                                | Neutral  | Negative     | Neutral     |
| Fertiliser curbs hit sowing in Khyber Pakhtunkhwa                                                   | Neutral  | Negative     | Neutral     |
| Petroleum minister blames closure of Pak-Iran border for LPG price hike                             | Neutral  | Negative     | Negative    |
| Travel cost falls 7.9pc since May in Pakistan                                                       | Neutral  | Negative     | Negative    |
| IT earnings drive 22.6pc growth in services exports                                                 | Positive | Neutral      | Positive    |
| Asia rice: Vietnam, Thai rice prices hit near two-year highs as India slips                         | Negative | Neutral      | Neutral     |
| Gold firms on softer oil prices, US midterm results awaited                                         | Positive | Neutral      | Neutral     |
| Bank Alfalah quits Kabul after 20 years                                                             | Negative | Neutral      | Neutral     |
| Malaysia's October palm oil stocks hit new peak as output surges                                    | Negative | Positive     | Positive    |
| Central bank raises policy rate by 50 basis points to 12pc                                          | Negative | Neutral      | Neutral     |
| Indian rupee nudges higher, forward premiums dip with focus on US midterm, oil moves                | Positive | Neutral      | Positive    |
| South African rand firms on softer oil; coalition talks in focus                                    | Positive | Neutral      | Neutral     |
| US dollar holds onto payrolls gains, NZ dollar rises after election                                 | Neutral  | Positive     | Positive    |
| Gold rises over 1% as softer oil prices ease inflation worries                                      | Neutral  | Positive     | Positive    |
| Govt increases diesel price by Rs2.16, petrol by Rs1.54 per litre                                   | Negative | Neutral      | Neutral     |
| Most Gulf bourses advance as Saudi defence pact countries push for peace                            | Positive | Neutral      | Neutral     |
| Consumer staple, financial stocks lift Sri Lankan shares                                            | Neutral  | Positive     | Neutral     |
| Nvidia probes whether CEO Huang was target of foreign spying as he admits affair                    | Neutral  | Negative     | Neutral     |
| Pakistan, Saudi Arabia investors launch fund to boost trade, investment                             | Positive | Neutral      | Positive    |
| North Korea rejects US allegation over Binance crypto heist                                         | Negative | Neutral      | Neutral     |
| Multinationals begin buying surplus tobacco                                                         | Positive | Neutral      | Positive    |
| Indian shares inch higher to close at 8-month high as crude oil drops                               | Neutral  | Positive     | Neutral     |
| Thai baht/US dollar weaker on Friday                                                                | Negative | Neutral      | Negative    |
| Global food prices edge lower                                                                       | Neutral  | Negative     | Negative    |
| Refinery audit could cut fuel prices by Rs40-50 per litre, say petroleum dealers                    | Neutral  | Negative     | Neutral     |
| P@SHA raises concern over NCCIA raids                                                               | Neutral  | Negative     | Negative    |
| Gold drops 1% on hawkish Fed comments ahead of US inflation data                                    | Neutral  | Negative     | Negative    |
| Australian shares hit 2-1/2-month high as lower oil prices fuel broad rally                         | Neutral  | Negative     | Neutral     |
| Rupee registers gain against US dollar                                                              | Neutral  | Positive     | Positive    |
| PM's adviser Haroon voices concern over small and medium enterprises loans                          | Neutral  | Negative     | Negative    |
| Gold drops over 1% on higher oil prices; US payrolls data in focus                                  | Neutral  | Positive     | Neutral     |
| Australia shares change gears to inch higher after RBA hikes rates as expected                      | Positive | Neutral      | Neutral     |
| Pakistan, Saudi Arabia agree to boost cooperation in oil, refineries and minerals                   | Neutral  | Positive     | Positive    |
| Govt mulls international arbitration against Etisalat to recover $800m PTCL sale dues               | Neutral  | Negative     | Neutral     |
| Aussie steadies as oil-fuelled risk rally offsets weak domestic surveys                             | Neutral  | Negative     | Neutral     |
| Soybeans dip as market weighs tighter US stocks against broader supply outlook                      | Neutral  | Negative     | Neutral     |
| Bangladesh's external debt increases almost threefold in decade                                     | Negative | Neutral      | Neutral     |
| Oil prices hit two-month lows as US downplays further Iran strikes                                  | Neutral  | Negative     | Neutral     |
| Petrol price dropped by Rs7.06 per litre, high-speed diesel by Rs3.71                               | Neutral  | Positive     | Negative    |
| SK Hynix unveils $75 billion shareholder return plan after posting record profit                    | Positive | Neutral      | Positive    |
| Wheat near multi-month lows as traders eye Russia-Ukraine talks                                     | Neutral  | Negative     | Neutral     |
| Gold price per tola sheds Rs1,500 in Pakistan                                                       | Neutral  | Negative     | Neutral     |
| Sri Lankan shares snap 6-session losing run as consumer staples, communication services rise        | Neutral  | Negative     | Positive    |
| Fundamentals improve despite shocks: SBP chief                                                      | Neutral  | Positive     | Positive    |
| SK Hynix to announce steps to boost shareholder returns on Wednesday                                | Neutral  | Positive     | Positive    |
| Wheat heads for ninth weekly loss despite US export boost                                           | Positive | Negative     | Neutral     |
| Pakistan’s road to export-led growth runs through industrial upgrading, not blanket incentives      | Positive | Neutral      | Positive    |
| Yuan holds steady as PBOC eases guidance, dollar firms                                              | Positive | Neutral      | Positive    |
| High returns draw over $700m foreign inflows into Pakistan’s govt securities                        | Neutral  | Positive     | Positive    |
| Soybeans and corn firm on higher oil prices, but set for weekly losses                              | Positive | Neutral      | Neutral     |
| FCC reserves ruling on petitions challenging Super Tax judgement                                    | Neutral  | Negative     | Neutral     |
| New private equity policy framework on the horizon to bring over $10bn in investments               | Neutral  | Positive     | Neutral     |
| Most Gulf equities gain on easing Iran fears after US midterms, earnings                            | Negative | Neutral      | Neutral     |
| Diesel rates drop, but LPG surge holds up relief for consumer                                       | Neutral  | Positive     | Positive    |
| Palm rises over 1% on bargain buying but still heads for weekly loss                                | Positive | Neutral      | Neutral     |
| BNP Paribas beats Q3 profit forecast, unveils €1.3 billion share buyback                            | Positive | Neutral      | Positive    |
| Indian rupee ends a tad higher as dollar slips after US midterms                                    | Neutral  | Positive     | Positive    |
| Ambani's Jio to make Mumbai trading debut after record $3.2 billion India IPO                       | Neutral  | Positive     | Positive    |
| High-speed diesel price crosses Rs400 with Re0.85 increase; no change in petrol rate                | Negative | Neutral      | Neutral     |
| Oil rebounds as Hormuz shipping attacks blunt hopes for Iran truce                                  | Neutral  | Negative     | Positive    |
| Riba deadline — ‘many a slip twixt cup and lip’                                                     | Negative | Neutral      | Neutral     |
| Palm gains over 2% on firmer soyoil, softer stock build                                             | Neutral  | Positive     | Positive    |
| Gold slips on oil-fuelled inflation fears ahead of Fed meeting                                      | Negative | Neutral      | Negative    |
| Govt raises petrol price by Rs1.54 per litre, high-speed diesel rate by Rs2.16                      | Negative | Neutral      | Neutral     |
| PSX extends recovery for third straight session                                                     | Neutral  | Negative     | Positive    |
| PSX: KSE-100 settles with over 3% gain as US-Iran tensions ease                                     | Neutral  | Positive     | Positive    |
| Peshawar High Court declares levy of excise duty on hand-stemmed tobacco illegal                    | Negative | Neutral      | Neutral     |
| Palm rises on stronger crude oil, Dalian soyoil                                                     | Neutral  | Positive     | Positive    |
| In Berlin meeting, Siemens affirms support for strengthening Pakistan's healthcare infrastructure   | Neutral  | Positive     | Neutral     |
| Global commodity prices to surge 23pc in 2026, warns World Bank                                     | Negative | Neutral      | Positive    |
| Gold gains on softer oil prices; Fed decision in focus                                              | Neutral  | Positive     | Positive    |
| Cathay Pacific orders 14 Airbus aircrafts to expand its fleet                                       | Neutral  | Positive     | Neutral     |
| Zinc hits two-week high as tight stocks spur bullish sentiment                                      | Positive | Neutral      | Positive    |
| German stocks hit record high after US midterm elections                                            | Neutral  | Positive     | Positive    |
| Copper edges up as tech rebound, lower oil lift risk appetite                                       | Neutral  | Positive     | Neutral     |
| Oil marketing companies expanding amid govt’s EV focus                                              | Neutral  | Positive     | Neutral     |
| Aluminium gains on supply uncertainty, broad risk-on mood                                           | Neutral  | Positive     | Positive    |
| Copper rebounds on firmer risk sentiment and tight supply in China                                  | Neutral  | Negative     | Positive    |
| ANZ misses some expectations, warns capital competition to keep rates higher                        | Neutral  | Negative     | Positive    |
| Editorial: A wheat price with no buyer, and a market that leaves farmers carrying most of the risk  | Neutral  | Negative     | Neutral     |
| Tesla to refund many Cybertruck deposits as demand exceeds production, Musk says                    | Neutral  | Negative     | Neutral     |
| PSX: KSE-100 crosses 180,000 level as buying continues                                              | Positive | Neutral      | Neutral     |
| Govt to maintain wheat reserves of up to 6m tonnes to ensure uninterrupted supply: minister         | Positive | Neutral      | Neutral     |
| Indian rupee finds its footing as oil worries cool, traders watch flow momentum                     | Negative | Neutral      | Neutral     |
| Australian shares close at lowest in over a week; miners, banks weigh                               | Neutral  | Negative     | Neutral     |
| Indian stocks post longest winning streak in nearly 5 months on FPI inflow hopes                    | Neutral  | Positive     | Neutral     |
| US bonds fall after Thursday’s rally                                                                | Neutral  | Negative     | Neutral     |
| Nepra tariff hike applies only to package beneficiaries, power division says                        | Negative | Neutral      | Negative    |
| Official rates of beef and mutton increased by Rs50-100 per kg in Karachi                           | Negative | Neutral      | Neutral     |
| Pakistan 'overperformer' in innovation, climbs 4 ranks globally in 2026: report                     | Neutral  | Positive     | Positive    |
| Pakistan's first Marble City being set up in Karachi: Sharjeel                                      | Positive | Neutral      | Neutral     |
| South African rand steady with local economic data, Fed decision in focus                           | Neutral  | Positive     | Neutral     |
| European shares flat as investors eye earnings; energy drags                                        | Neutral  | Negative     | Neutral     |
| London copper eases on rising LME stocks, demand worries                                            | Negative | Positive     | Positive    |
| China's yuan hits over 4-year high, set for fourth monthly gain                                     | Neutral  | Positive     | Positive    |
| Lamborghini says Middle East deliveries have returned to normal                                     | Neutral  | Positive     | Neutral     |
| Is economic strain pushing middle-class families to the brink?                                      | Neutral  | Negative     | Neutral     |
| Copper edges lower as higher oil, AI doubts weigh                                                   | Neutral  | Negative     | Neutral     |
| Petrol price down by Rs6.59 per litre, high-speed diesel by Rs4.25 in fifth straight reduction      | Positive | Negative     | Neutral     |
| Oil rises over 1% after Saudi Arabian refinery attack reignites supply risk                         | Negative | Neutral      | Positive    |
| LPG strike postponed after talks                                                                    | Neutral  | Negative     | Neutral     |
| Palm extends losses on expectations of record October inventories                                   | Neutral  | Negative     | Neutral     |
| Australia's central bank lifts rates to 18-year high, split vote points to pause ahead              | Neutral  | Negative     | Neutral     |
| Nepra raises special industrial tariff to Rs25.30 per unit, despite dissent                         | Negative | Neutral      | Neutral     |
| Pakistan's auto policy needs predictable taxes, not just low ones                                   | Negative | Neutral      | Neutral     |
| Reactions to Nvidia's probe into CEO Jensen Huang                                                   | Neutral  | Negative     | Neutral     |
| Gulf markets gain on hopes Iran strikes will stay off the table                                     | Neutral  | Negative     | Positive    |
| Consumer goods companies in Pakistan report improved sales amid rising inflation                    | Neutral  | Positive     | Positive    |
| Pakistan State Oil profit jumps to Rs25.56bn                                                        | Positive | Neutral      | Positive    |
| Petrol price slashed by Rs9.41 per litre, high-speed diesel by Rs5.56                               | Positive | Neutral      | Neutral     |
| India bonds set to rally along Treasuries as Democratic win drives oil to two-month low             | Neutral  | Positive     | Positive    |
| Modest rise in exports to US, imports surge                                                         | Neutral  | Positive     | Positive    |
| Sri Lankan shares climb as financials gain                                                          | Neutral  | Positive     | Positive    |
| Pakistan, China sign agreement to operationalise green channel at Sost-Khunjerab border             | Neutral  | Positive     | Neutral     |
| Govt reserves 10pc of local LPG for state-owned firms                                               | Positive | Neutral      | Neutral     |
| Sales tax invoices mandatory on advance payments                                                    | Positive | Neutral      | Neutral     |
| Pakistan reopens Gabd border crossing with Iran, restores bilateral trade after weeklong suspension | Neutral  | Positive     | Neutral     |
| Chicago wheat falls on Russia-Ukraine peace talk hopes                                              | Negative | Neutral      | Negative    |
| Centre spent Rs5tr on devolved subjects in violation of Constitution, Senate panel head says        | Neutral  | Negative     | Neutral     |
| Thai baht/US dollar stronger on Thursday                                                            | Neutral  | Positive     | Positive    |
| Rupee records gain against US dollar                                                                | Neutral  | Positive     | Positive    |
| Talks on investment treaty with Canada make progress                                                | Positive | Neutral      | Neutral     |
| Indian stocks buck global tech rout, post best week in 6 years                                      | Negative | Neutral      | Neutral     |
| Currency markets subdued ahead of pivotal central bank week                                         | Neutral  | Negative     | Neutral     |
| Panel questions traders’ low tax registration                                                       | Negative | Neutral      | Neutral     |
| 'Pakistan’s battery storage imports hit 4.5GW in first six months of 2026'                          | Neutral  | Negative     | Neutral     |
| World food prices dip in October, but remain higher than a year ago                                 | Neutral  | Positive     | Positive    |

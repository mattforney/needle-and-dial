# Trims the filtered measurement would change (27 Nov 2026)

## Review (27 Nov 2026)

Matt listened to the 64 files whose filtered trim cuts 0.5 s or more at an end, as now-vs-proposed clips (research/loudness/remeasure/clips/: `render.py` renders them from `manifest.json`, as the `trim-clips` branch did until 4 Dec, and `results.json` has what each measured). 58 were fine and now carry the filtered measurement (`hp: 20` in catalog/measurements.json). Six cut something and keep the unfiltered trims:

- WNOC JohannSebastianBach-32-GoldbergVariationsBwv.988-AriaDaCapo (end 6.7 s more cut)
- WHOD Crime Classics 1954-01-13 (028) How Supan Got the Hook Outside Bombay (end 1.1 s more cut)
- KPRY Gunsmoke 54-10-09 (130) Love of a Good Woman (end 1.0 s, start 1 s more cut)
- WNOC FranzSchubert-SonataInDMajorD.850-04-Rondo.AllegroModerato (end 0.7 s more cut)
- KPRY Fort Laramie 56-08-19 ep30 Goodbye Willa (start 0.5 s more cut)
- KPRY Have Gun—Will Travel 1960-02-14 (065) The Dollhouse in Diamond Springs (end 0.5 s more cut)

Since six of the 64 cut something, the 59 smaller changes (under 0.5 s) were not applied unheard either.

Through the 20 Hz high-pass, the quiet stretch at the ends of some files measures as silence where rumble or hum below hearing kept it above −50 dBFS before. Taken whole, the remeasure (`measurements.json` here) would change the trims of 123 files: 158 s more cut in all, 0.2 s less. These wait for a listen before they air, since for the quietest transfers −50 dBFS is close to the program, and a cut could take a quiet fade rather than silence. Until then the levels keep the trims from the unfiltered measurement, which cuts less. Quietest program first; a positive figure is more cut.

| Pool | File | Start cut changes by | End cut changes by | Program level, dBFS (before → through the high-pass) |
|---|---|---|---|---|
| g78 | Valse in A Flat Op. 42 - SERGEI RACHMANINOFF.mp3 | 0.2 s | – | -43.5 → -44.6 |
| poems | laughing_corn_sandburg_blb_64kb.mp3 | – | -0.1 s | -43.9 → -44 |
| g78 | The Last Rose of Summer - Luisa Tatrazzini.mp3 | 0.2 s | 0.1 s | -40.7 → -41.4 |
| g78 | PRETTY LITTLE BABY - PHIL BAKER'S BAD BOYS.mp3 | 1.2 s | – | -40.3 → -40.3 |
| stories | cats_of_ulthar_hp_lovecraft_cnc_64kb.mp3 | – | 0.1 s | -38.7 → -38.7 |
| g78 | MORNING, NOON AND NIGHT - A. PALET GALLARINI.mp3 | 0.1 s | 0.1 s | -37.8 → -38.6 |
| g78 | THE SWALLOWS - VIRGINIA REA - Bingham - Cowen.mp3 | 0.2 s | – | -36.3 → -38.5 |
| g78 | WEDDING MARCH - Mendelssohn.mp3 | 4.3 s | – | -38.5 → -38.5 |
| poems | kublai_khan_coleridge_py_64kb.mp3 | 2.3 s | 2.1 s | -21.9 → -38.3 |
| works | JohannSebastianBach-32-GoldbergVariationsBwv.988-AriaDaCapo.mp3 | – | 6.7 s | -37.7 → -37.6 |
| poems | as_kingfishers_catch_fire_hopkins_dhf_64kb.mp3 | 1.2 s | 0.9 s | -19.4 → -37.1 |
| poems | familiar_faces_lamb_py_64kb.mp3 | 2.1 s | 2.1 s | -21.8 → -36.4 |
| g78 | La Gazza Ladra Overture - Rossini.mp3 | 0.1 s | – | -34.6 → -34.6 |
| poems | abou_hunt_py_64kb.mp3 | 1.9 s | 1.5 s | -28.7 → -34.4 |
| g78 | When You And I Were Young Maggie - Carl Williams.mp3 | – | 0.1 s | -34.3 → -34.3 |
| g78 | THE GIRL I LEFT BEHIND ME - Mr. John Terrell.mp3 | – | 0.1 s | -34.2 → -34.2 |
| stories | last_lesson_daudet_dp_64kb.mp3 | 0.9 s | 4.2 s | -37 → -34 |
| poems | last_rose_moore_py_64kb.mp3 | 1.4 s | 1.4 s | -28.2 → -33.8 |
| g78 | Where My Dear Lady Sleeps - Reinald Werrenrath.mp3 | – | 0.3 s | -33.6 → -33.6 |
| stories | occurrence_owl_creek_bridge_bierce_szp_64kb.mp3 | 0.7 s | 6.2 s | -26.9 → -33.4 |
| g78 | The World Is Waiting for the Sunrise - Billy West.mp3 | – | 0.3 s | -33.2 → -33.3 |
| poems | irish_emigrant_selina_py_64kb.mp3 | 1.5 s | 0.8 s | -18.9 → -33.3 |
| poems | jenny_hunt_py_64kb.mp3 | 1.7 s | – | -28.5 → -33.2 |
| poems | love_age_peacock_py_64kb.mp3 | 1.9 s | 2.5 s | -18.9 → -33 |
| g78 | Livet i Finnskogarne - Karl Karlsson Jularbo & Helge Erichson.mp3 | – | 0.4 s | -32.9 → -32.9 |
| g78 | Wie mein Uhnerl zwanzig Fahr - Fred Carlo.mp3 | – | 0.2 s | -32.7 → -32.7 |
| stories | beauty_and_the_beast_beaumont_t_64kb.mp3 | 0.7 s | 6.8 s | -9.6 → -32.5 |
| g78 | Baby Sister Blues - MacDowell Sisters - Henry I. Marshall.mp3 | 0.1 s | – | -31.8 → -32 |
| g78 | Mary of Argyle - Colin O'More - Nelson - Jefferys.mp3 | – | 0.1 s | -31.5 → -31.5 |
| g78 | Gianni Schicchi - O mio babbino caro - FLORENCE EASTON.mp3 | – | 0.1 s | -30.8 → -31.4 |
| whodunit | Crime Classics 1954-01-13 (028) How Supan Got the Hook Outside Bombay.mp3 | – | 1.1 s | -31.2 → -31.1 |
| g78 | Afterwards - Reed Miller - John W. Mullen.mp3 | – | 0.7 s | -30 → -30.9 |
| g78 | O Sole Mio - Giulio Crimi - Vocalion Orchestra.mp3 | – | 0.1 s | -30.9 → -30.9 |
| g78 | La Percanta Esta Triste - Carlos Gardel - V. Greco.mp3 | 0.1 s | – | -30.7 → -30.8 |
| g78 | The Willow Song.mp3 | – | 0.1 s | -30.7 → -30.8 |
| g78 | Whispering Flowers - Fr. von Blon.mp3 | – | 0.5 s | -30.6 → -30.8 |
| g78 | My Bird of Paradise Medley - Jaudas' Society Orchestra.mp3 | – | 0.6 s | -30.5 → -30.7 |
| g78 | THE NEW YORK GLIDE - ETHEL WATERS - ALBURY'S BLUE AND JAZZ SEVEN.mp3 | – | 0.1 s | -30.6 → -30.7 |
| g78 | Ride of the Valkyries - American Symphony Orchestra.mp3 | 0.1 s | 0.8 s | -30.2 → -30.5 |
| g78 | Spanish Rose - Cyril Travis - Kaplan's Melodists.mp3 | 0.2 s | – | -30.4 → -30.4 |
| saddle | Gunsmoke 54-10-09 (130) Love of a Good Woman.mp3 | 1 s | 1 s | -31.3 → -30.1 |
| saddle | Have Gun—Will Travel 1960-02-14 (065) The Dollhouse in Diamond Springs.mp3 | – | 0.5 s | -30.6 → -30 |
| g78 | Keep the Home-Fires Burning ('Til the Boy - John McCormack.mp3 | 0.2 s | – | -29.3 → -29.3 |
| stories | taming_the_bicycle_twain_ep_64kb.mp3 | – | 0.3 s | -29.4 → -29.3 |
| saddle | Frontier_Town_49-xx-xx_ep12_Return_of_the_Badmen.mp3 | 0.7 s | 3.3 s | -29.9 → -29.2 |
| g78 | Entry of the Gladiators March - Julius Fucik.mp3 | – | 0.6 s | -28.9 → -29.1 |
| whodunit | BIMB 53-02-14 (152) The Artie Blanchard Case.mp3 | – | 0.1 s | -29.5 → -29.1 |
| g78 | Paprika - Pacific Coast Players - David.mp3 | 0.1 s | – | -29 → -29 |
| saddle | Fort_Laramie_56-09-30_ep36_A_Small_Beginning.mp3 | 0.4 s | – | -28.9 → -28.9 |
| stories | deacon_lampton_cs_64kb.mp3 | – | 4 s | -27.2 → -28.9 |
| saddle | Frontier_Town_49-xx-xx_ep04_Marie.mp3 | – | 0.4 s | -29.3 → -28.8 |
| laugh | PhilHarris50-12-03157TheMissingBaby.mp3 | 0.7 s | – | -29 → -28.7 |
| saddle | Gunsmoke 56-12-09 (244) Braggart's Boy.mp3 | 1.3 s | 1 s | -29.4 → -28.3 |
| saddle | Fort_Laramie_56-08-19_ep30_Goodbye_Willa.mp3 | 0.5 s | – | -28.9 → -28.2 |
| stories | story_of_an_hour_chopin_ho_64kb.mp3 | – | 0.7 s | -28.1 → -28.1 |
| g78 | Social Club - Gonzalez y su Orquesta - M. Martinez P..mp3 | – | 0.1 s | -28 → -28 |
| works | FranzSchubert-SonataInDMajorD.850-04-Rondo.AllegroModerato.mp3 | – | 0.7 s | -27.8 → -27.8 |
| saddle | Have Gun—Will Travel 1960-05-01 (076) Dressed to Kill.mp3 | 0.1 s | – | -28.7 → -27.7 |
| stories | diamond_necklace_maupassant_aa_64kb.mp3 | 0.6 s | – | -24.1 → -27.7 |
| g78 | SOCIETY BLUES - KID ORY'S SUNSHINE ORCHESTRA.mp3 | 0.1 s | – | -27.3 → -27.5 |
| g78 | When Hearts Are Young - Max Terr's Orchestra.mp3 | – | 0.4 s | -27.5 → -27.5 |
| stories | pit_and_the_pendulum_64kb.mp3 | – | 0.1 s | -27.4 → -27.4 |
| poems | jabberwocky_lc_jc_64kb.mp3 | 0.2 s | – | -27.5 → -27.2 |
| stories | balder_mabie_bd_64kb.mp3 | – | 1.2 s | -23.8 → -27.2 |
| saddle | Frontier_Town_49-xx-xx_ep28_The_Coach_That_Arrived_Missing.mp3 | 0.5 s | 0.8 s | -27.4 → -27.1 |
| saddle | Frontier_Town_49-xx-xx_ep20_Valley_of_the_Varmints.mp3 | – | 1.7 s | -27.7 → -27 |
| laugh | Our Miss Brooks 1949-12-25 (072) The Magic Christmas Tree.mp3 | – | 0.6 s | -27 → -26.9 |
| saddle | Gunsmoke 55-09-17 (179) Thoroughbreds.mp3 | 0.5 s | – | -27.7 → -26.7 |
| laugh | PhilHarris53-05-10249MothersDayGiftTrouble.mp3 | 0.1 s | – | -27 → -26.7 |
| laugh | Our Miss Brooks 1949-01-16 (024) Student Government Day.mp3 | 0.2 s | – | -26.6 → -26.6 |
| laugh | PhilHarris51-05-27182ContractWorries.mp3 | 0.2 s | 0.3 s | -26.9 → -26.5 |
| rocket | Planet_Man_50-xx-xx_ep13_On_a_Scout_Ship.mp3 | 0.2 s | – | -26.5 → -26.4 |
| whodunit | Richard Diamond 49-07-02 (011) The Bloody Hat Case.mp3 | – | 0.1 s | -27.2 → -26.4 |
| stories | little_french_and_his_water_lots_morris_as_64kb.mp3 | 0.2 s | – | -26.3 → -26.4 |
| saddle | Frontier_Town_49-xx-xx_ep36_Bullets_for_Boot_Hill.mp3 | 0.6 s | 0.4 s | -26.4 → -26.2 |
| laugh | PhilHarris52-03-16207ChoosingWhereToGoOnVacation.mp3 | 0.8 s | 0.2 s | -26.5 → -26.2 |
| g78 | Of all the Wrongs You Done  - Clarence Williams' Blue Five.mp3 | – | 0.7 s | -25.5 → -26.1 |
| midnight | Escape_50-04-28_-108-_Something_for_Nothing.mp3 | – | 0.1 s | -26.1 → -26.1 |
| works | FranzSchubert-SonataInEFlatMajorD.568-04-AllegroModerato.mp3 | – | 1.3 s | -26 → -26 |
| g78 | Adios Pilar - Roberto Firpo - Orquesta Tipica.mp3 | – | 1 s | -23.9 → -25.8 |
| midnight | Suspense 450705 148 The Last Detail (128-44) 28263 29m28s.mp3 | – | 0.1 s | -25.8 → -25.8 |
| g78 | In the Sweet Bye and Bye - Haydn Quartet.mp3 | – | 0.4 s | -25.3 → -25.3 |
| midnight | Escape_50-12-17_-137-_Wild_Jack_Rhett_-John_Dehner-_-2-.mp3 | – | 0.1 s | -25.4 → -25.3 |
| stories | toys_of_peace_saki_tyj_64kb.mp3 | – | 0.5 s | -25.1 → -25 |
| saddle | Frontier_Town_49-xx-xx_ep44_The_Badlands.mp3 | 0.9 s | – | -25.1 → -24.9 |
| poems | for_annie_poe_ac_64kb.mp3 | 2.4 s | – | -25 → -24.9 |
| saddle | Fort_Laramie_56-10-21_ep39_Indian_Scout.mp3 | – | 0.1 s | -24.9 → -24.8 |
| rocket | Planet_Man_50-xx-xx_ep02_Orbit_the_Moon.mp3 | – | 0.2 s | -24.8 → -24.8 |
| works | FranzSchubert-SonataInCMinorD.958-04-Allegro.mp3 | – | 0.8 s | -24.6 → -24.6 |
| whodunit | Richard Diamond 50-04-26 (051) The Ralph Baxter Case.mp3 | – | 0.1 s | -24.9 → -24.6 |
| works | FranzSchubert-SonataInAMinorD.845-04-Rondo.AllegroVivace.mp3 | – | 2 s | -24.4 → -24.4 |
| saddle | Gunsmoke 56-04-29 (212) Doc's Reward.mp3 | 0.3 s | – | -25.6 → -24.4 |
| poems | christmas_bells_longfellow_pmk_64kb.mp3 | – | 0.1 s | -24.3 → -24.3 |
| stories | young_goodman_brown_hawthorne_btr_64kb.mp3 | – | 1.3 s | -24.1 → -24 |
| rocket | Planet_Man_50-xx-xx_ep14_Preparing_to_Blast_Off.mp3 | – | 0.3 s | -23.7 → -23.7 |
| midnight | Suspense 600410 848 Two Horse Parlay (128-44) 23062 24m15s.mp3 | 0.5 s | 0.4 s | -24.3 → -23.6 |
| g78 | Cuarto Lagrimas - Francisco Canaro y su Orquesta Tipica.mp3 | – | 0.7 s | -22.6 → -23.4 |
| saddle | Gunsmoke 61-02-19 (463) Kitty Love.mp3 | – | 5 s | -23.5 → -23.3 |
| shows | John_Mayer_2008-08-02_t17.mp3 | – | 0.4 s | -22.7 → -22.7 |
| saddle | Gunsmoke 60-05-29 (425) Bad Seed.mp3 | 1.2 s | – | -22.6 → -22.6 |
| whodunit | Let George Do It 1949-12-19 (171) Follow That Train!.mp3 | 2.2 s | 1.2 s | -22.4 → -22.6 |
| g78 | Maria, Mari - Beniamino Gigli - Vincenzo Russo.mp3 | – | 0.9 s | -21.5 → -21.9 |
| works | FranzSchubert-SonataInAMinorD.784-03-AllegroVivace.mp3 | – | 1.1 s | -21.8 → -21.8 |
| saddle | 1954-01-24 Ep 19 Helen Bricker.mp3 | 0.7 s | 0.6 s | -22.1 → -21.7 |
| works | FranzSchubert-SonataInAMajorD.664-03-Allegro.mp3 | – | 0.1 s | -21.4 → -21.4 |
| g78 | Corn on The Cob - Cliff Hess - Banta & Hess with Selvin's Orchestra.mp3 | – | -0.1 s | -20.6 → -20.7 |
| laugh | AbbottAndCostello46-10-10LouIsHallucinating.mp3 | 0.1 s | – | -20.7 → -20.7 |
| saddle | 1953-11-08 Ep 08 The Capture Of Stacy Gault.mp3 | – | 0.3 s | -20.7 → -20.7 |
| works | FranzSchubert-SonataInAMinorD.959-04-Rondo.Allegretto.mp3 | – | 1.1 s | -20.3 → -20.3 |
| saddle | 1954-04-22 Ep 30 Johnny Springer.mp3 | 0.8 s | – | -20 → -19.9 |
| shows | Rad2006-04-21.sbd.flac.d2t21.mp3 | – | 18.1 s | -20.6 → -19.9 |
| free | RidingAloneForThousandsOfMiles-BrickCityLoveSong.mp3 | 2.5 s | – | -20.1 → -19.8 |
| free | 10-NS050-Artie-Appleseed_Chipembere-trad.mp3 | 0.4 s | 0.2 s | -19.3 → -19.3 |
| free | 07-NS050-Naked-House_Basement.mp3 | 0.3 s | – | -19 → -19 |
| free | 3-Theory_Of_Colour.mp3 | 0.7 s | 1 s | -17.9 → -17.9 |
| free | UnderscoreOrkestra-BalancingAct.mp3 | – | 0.1 s | -17.7 → -17.7 |
| free | 2-Twenty_Squares_Of_Light.mp3 | 1 s | 1.4 s | -17.6 → -17.5 |
| free | 5-Mosquito.mp3 | 0.7 s | 2.4 s | -16.8 → -16.8 |
| free | 02_-_echo_lali_-_le_velo_sauvage.mp3 | 0.2 s | – | -14.6 → -14.7 |
| free | 1-Winter_Flowers.mp3 | 1.2 s | 1.2 s | -14.6 → -14.6 |
| saddle | 1954-06-10 Ep 37 The New Sheriff.mp3 | 0.2 s | – | -14.2 → -14.2 |
| free | 6-A_Sister_For_Clare.mp3 | 0.6 s | 2.7 s | -14.2 → -14.2 |
| free | 7-Metal_For_Blue_Sky_Thinkers.mp3 | 1.2 s | – | -11.9 → -11.9 |

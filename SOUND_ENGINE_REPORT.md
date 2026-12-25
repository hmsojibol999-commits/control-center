# Sound engine রিপোর্ট (2026-12-25)

Sajib-এর নির্দেশ: এই রিপোর্ট অনুযায়ী engine ঠিক হবে। লক্ষ্য: যেকোনো ভিডিওতে সব ধরনের সাউন্ড ভালো হতে হবে। Sajib OK না বলা পর্যন্ত engine বদল বা নতুন রেন্ডার নয়।

## কীভাবে যাচাই হয়েছে
dev-এর কোড পড়া, আর render image-এ অডিও মাপা (নতুন ভিডিও রেন্ডার ছাড়া): প্রতিটি সাউন্ড আলাদা করে, আসল mux দিয়ে timing পরীক্ষা, আর দেওয়া ভিডিওর (job ace0d7f7130f4ab48c6c2856c3c70b06) অডিও। কানে শোনা হয়নি।

## A. প্রমাণিত সমস্যা (গুরুত্ব অনুযায়ী)

### P0-1. শেষ ধাপের loudnorm লেভেল ওঠানামা করায়
`render_html.mux` final_level: single-pass `loudnorm`। কৃত্রিম পরীক্ষা (একটানা একই আস্তে tone, 20-30 s-এ জোরে অংশ): আস্তে অংশের gain 5 s ও 15 s-এ +21.8 dB, 19 s-এ +13.9, 31 s-এ -2.7, 35-50 s-এ +2.4; জোরে অংশ -6.2। অর্থাৎ আস্তে আর জোরের 28 dB ফারাক শুরুতে প্রায় মুছে যায়, আর একই সাউন্ড ভিন্ন সময়ে ভিন্ন জোরে শোনা যায়। voice ছাড়া ও সাধারণ (v1) voice ভিডিও দুটোতেই এই ধাপ আছে; পরীক্ষা voice ছাড়া হয়েছে।
ঠিক করা: আগে পুরো mix মাপা, তারপর একটাই স্থির gain + limiter।

### P0-2. সাউন্ডগুলোর জোর সমান নয়
`sound_assets.prepare` সব ফাইলের শুধু peak 0.7 করে। একই volume-এ সবচেয়ে জোরের 400 ms অংশ: recorded -34.3 থেকে -7.1 dB (median -19.4), synth -39.8 থেকে -11.4 dB। উদাহরণ: click_real -30.3, vibes_c3 -7.1। (খুব ছোট click এই মাপে কিছুটা কম দেখায়, তবু ফারাক বড়।)
ঠিক করা: catalog-এ প্রতি সাউন্ডের gain, ধরন অনুযায়ী loudness target।

### P0-3. Room tone অনেক জোরে
Room tone-ও peak 0.7-এ তোলা হয় (400 ms মাপে -12.5 থেকে -14.5 dB, impact-এর সমান)। Test-এ volume 0.5: atmosphere stem -25.2 dB, music -29.0, effects -22.5। অর্থাৎ পটভূমির শব্দ music-এর চেয়ে জোরে ছিল। rec_room_apartment 17.27 s, তাই 17.3-20 s ফাঁকা; spectrogram-এ 15.7 kHz-এর কাছে একটানা দাগ (কানে যাচাই হয়নি)।
ঠিক করা: atmosphere-এর আলাদা অনেক নিচু target, দরকারে loop।

### P0-4. ভুল জায়গা ধরে timing (peak anchor)
`sound_plan.resolve` সবচেয়ে জোরের মুহূর্তকে ঘটনার সময়ে বসায়। Riser, swell, impact_cinema-র জন্য ঠিক। আঘাতের শব্দে ভুল: vibes_c3-এর আওয়াজ শুরুতেই (0.002 s) বাজে কিন্তু peak 0.40 s-এ, তাই ঘটনার 0.4 s আগে শোনা যায়। একই ধরন: marimba_c2 0.18, vibes_b3 0.17, vibes_e3/c5 0.11 s। kenney maximize_001 0.24 s, switch_001 0.12 s।
ঠিক করা: catalog-এ প্রতি সাউন্ডে anchor = onset বা peak।

### P0-5. দৃশ্য সাউন্ডের timing জানে না
Page পায় VOICE ও খালি SFX; সাউন্ড কখন শুরু বা peak তা পায় না, তাই test page-এ হাতে লেখা সংখ্যা। ফল (সাউন্ড বনাম animation): whoosh_air 0.36 s দেরি, whoosh_mid 0.35, whoosh_long 0.30, swoosh_small 0.21 s দেরি; vibes_c3 0.40 s আগে; bass_drum_swell শুরু 42.75 s-এ (drum-এর আলো তখনই শুরু হয়), কিন্তু progress bar আসে 46.4 s-এ (3.65 s দেরি)।
ঠিক করা: engine page-এ `window.SOUNDS` {name: onset, peak, length} দেবে; animation ওখান থেকে চলবে।

### P1
- কোনো recorded সাউন্ড না থাকলে সব effect-এ lowpass 7500 Hz + limiter 0.35 (ভোঁতা শোনাতে পারে)। একটা recorded থাকলে synth-ও এই filter পায় না, অর্থাৎ আচরণ অসম। synth music-এ lowpass 9000 + loudnorm।
- `sound_qa` শুধু peak আর effect stem দেখে। মিশ্র stem-এ 9টা cue 'off'; আলাদা করে পরীক্ষায় 100টার 98টা ok, বাকি 2টা শুধু vibes_c3 (-140 ms)। অর্থাৎ বেশিরভাগ 'off' overlap-জনিত ভুল সতর্কতা। onset, loudness balance, দৃশ্য: কিছুই পরীক্ষা হয় না।
- স্থির 10 ms অডিও দেরি (সম্ভবত দুটো alimiter; কারণ যাচাই হয়নি)।

- সাউন্ড ব্যবহারের নিয়ম জোর করে মানানো হয় না: একসাথে সর্বোচ্চ ৩টা আর একটাই lead, এই সতর্কতা শুধু `sound_plan.compile_plan`-এ আছে। page-এর `window.SFX` পথে `render_html` কেবল `resolve` চালায়, তাই কোনো সতর্কতা আসে না। ঠিক করা: render report-এ ওই পথেও একই সতর্কতা (C-র ধাপ 4-এর সাথে)।

### P2 (যাচাই বাকি)
- 54টা catalog সাউন্ডের একটাও কানে যাচাই হয়নি (`not ear-checked`)।
- আসল voice + SFX + music একসাথে পরীক্ষা হয়নি। 6টা bed-এর 5টা শোনা হয়নি।
- Test ভিডিও অতিরিক্ত ভিড় (প্রায় 100 cue + bed + room tone)। পরের পরীক্ষা: একবারে একটা সাউন্ড।

## B. অন্য agent-এর মত যাচাই

### DeepSeek
| দাবি | ফল |
|---|---|
| aresample=async না থাকায় drift | ভুল। effect 1/30/58 s-এ একই +10.0 ms; দেওয়া ভিডিওর 6টা অংশেই 9.95 ms। drift নেই |
| -vsync cfr দরকার | ভুল। video copy হয়; frame jitter 0, late frame 0 |
| atempo-র পর PTS reset দরকার | ভুল। tempo 1.0 ও 1.15-এ একই ফল (voice-এর জায়গায় noise burst, প্রায় -21 ms স্থির); test ভিডিওতে voice-ই নেই |
| loudnorm latency জমে | latency অংশ ভুল (স্থির)। তবে loudnorm সত্যিই সমস্যা, অন্য কারণে (P0-1) |
| adelay integer ms জমে drift | ভুল। প্রতি line আলাদা, সর্বোচ্চ 1 ms |
| SFX chain-এ asetpts নেই | কোনো প্রভাব মাপা যায়নি |
| sync যাচাই নেই | আংশিক সত্য। effect stem যাচাই আছে; final ফাইল বা দৃশ্যের যাচাই নেই |

### GPT
| দাবি | ফল |
|---|---|
| পুরো track পিছিয়ে নেই | সত্য |
| visual আর audio-র timing আলাদা, হাতে লেখা | সত্য (P0-5) |
| whoosh-এ movement আগে শুরু | সত্য |
| instrument-এ আলো দেরিতে | vibes ও marimba_c2-এ সত্য; বাকি বেশিরভাগ note-এ ফারাক 0.05 s-এর মধ্যে |
| প্রায় 100 cue, অতিরিক্ত ভিড় | সংখ্যা সত্য (103); 'ভিড়' মতামত |
| asset কানে যাচাই হয়নি | সত্য |
| loudness -18.6 LUFS | ভুল। মাপা -14.9 LUFS, true peak -1.3 |
| shared timing source, isolated test, event-wise report | ভালো প্রস্তাব, রাখা হলো |

## D. ভিডিও দেওয়ার নিয়ম (Sajib, 12-25: engine-এর ভেতরে বসবে)
1. পুরো রেন্ডার একবার: ফ্রেমের আগে পুরো অডিও mix + পরীক্ষা, আর গুরুত্বপূর্ণ মুহূর্তের কয়েকটা ফ্রেম। (এখন অডিও বসে ফ্রেম রেন্ডারের পরে।)
2. FAIL হলে ভারী রেন্ডার শুরু হবে না, ভিডিওও দেওয়া হবে না।
3. শুধু অডিওতে ভুল থাকলে ফ্রেম আবার রেন্ডার না করে অডিও বদলানোর ব্যবস্থা।
4. Sajib-এর কানে অনুমোদিত সাউন্ডের তালিকা; engine সাধারণত সেগুলোই নেবে।
5. বড় ভিডিওর আগে 10-15 s নমুনা।

সীমা: speech-এর জন্য `analyze_media ear` আছে, কিন্তু effect বা music শুনতে সুন্দর কি না বিচার করার টুল নেই।

## C. কাজের ক্রম ও পাশ করার শর্ত
1. Final level: স্থির gain। শর্ত: উপরের tone পরীক্ষায় সময়ভেদে gain ফারাক 1 dB-এর মধ্যে।
2. প্রতি সাউন্ডের loudness + atmosphere target। শর্ত: একই ধরনে ±3 dB; room tone music-এর নিচে।
3. anchor (onset/peak) + `window.SOUNDS`। শর্ত: আঘাতের শব্দে দৃশ্য আর onset 1 frame (17 ms)-এর মধ্যে।
4. QA: প্রতি cue আলাদা যাচাই, onset, loudness, fallback report।
5. synth filter-এর অসমতা।
6. কানে যাচাই: ছোট audition (একবারে একটা সাউন্ড, নম্বরসহ, music ছাড়া)। Sajib-এর রায়ে catalog থেকে বাদ/বদল।
7. তারপর voice + music সহ ছোট পরীক্ষা, সবশেষে পূর্ণ ভিডিও।

প্রতিটি ধাপ আগে unit test ও অডিও মাপায় পাশ করবে; রেন্ডার শেষে।

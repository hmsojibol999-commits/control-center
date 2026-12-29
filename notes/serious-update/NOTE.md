# সিরিয়াস আপডেট নোট: 12-29 আলোচনা (শুধু প্ল্যানিং)
মূল প্ল্যান: project `serious-update-note`। Sajib না বলা পর্যন্ত প্রজেক্ট চালু বা ইঞ্জিন কোড বদল নয়।

## ক্রম অনুযায়ী কথা
1. 2D না 3D সহজ: উত্তর 2D; 3D দৃশ্য শুধু দরকার হলে।
2. Sajib রোবোটিক ভিডিও পাঠায় এবং লক্ষ্য জানায়। বিস্তারিত প্ল্যানের A-F অংশে। লেখার লিমিট যেন আপডেট না আটকায়।
3. প্রথমবার নোট সেভ বাতিল হয়; পরে Sajib বুঝে অনুমোদন দেয়। প্রজেক্ট চালু আলাদা, সে বললে।
4. উন্নতির প্রস্তাব: বর্তমান FX.character শুধু সামনের দিক, হাঁটা এক জায়গায়। নতুন rig, হাত-মুখের সেট, motion library, props, GSAP (ফ্রি), ফ্রেম যাচাই।
5. রেফারেন্স ছবি ওয়েবে খুঁজে পাওয়া যায়নি; Sajib-ও রেফারেন্স ভিডিও পায়নি।
6. সৎ অনুমান: লেভেল 1 পুতুল (এখন), 2 পরিষ্কার শিক্ষামূলক কার্টুন (লক্ষ্য), 3 ভালো rig অ্যানিমেশন (কিছু ক্লোজ-আপে কাছাকাছি হতে পারে), 4 সিনেমা/অ্যানিমে (আশা নয়)।
7. প্রস্তাবিত পরীক্ষা: 8-10 সেকেন্ডের ক্লিপ, Sajib বললে।
8. লক্ষ্য: ইমোশন দেখাতে পারে এমন চরিত্র; শরীর, কথা বলার মুখ, জিনিস ধরা/ব্যবহার, চলা; রোবোটিক নয়।
9. চরিত্রের চেহারা নিয়ে Sajib নিশ্চিত নয়; নমুনা ছবি চেয়েছে। নমুনা: character-sample.py (স্থির ছবি, নড়াচড়া পরীক্ষা হয়নি)। তার মতামত বাকি।

## পরের অংশ (12-29)
10. প্রথম নমুনা 3/10; পাস 8-9/10। শরীর, ড্রেস, প্যান্ট, জুতা, হাত সবচেয়ে রোবোটিক; মুখ চলনসই। শিশু হলে একটু লম্বা।
11. যা রেডিমেড করা সম্ভব সব লাইব্রেরি (ওপেন সোর্স আগে, বাণিজ্যিক লাইসেন্স যাচাই, এক স্টাইল, ক্যাটালগ, প্রিভিউ পাস)। গল্প, আবেগ, টাইমিং প্রতিবার সৃজনশীল।
12. Sajib ChatGPT দিয়ে ছেলে+মেয়ে রেফারেন্স শিট বানায় (1000173497.png) এবং প্রমাণ স্ক্রিনশট দেয় (1000173498.jpg)। এটাই Master Reference: মুখ একই, ড্রেস/চুল/বয়স বদলে অনেক চরিত্র, সাথে ম্যাচ করা পরিবেশ।
13. মেয়ের পার্টস শিট (1000173499.png) এল।

## বর্তমান কাজ: শুধু লাইব্রেরি সংগ্রহ (প্ল্যানিং)
নিয়ম: এজেন্ট প্রম্পট দেয়, Sajib ChatGPT দিয়ে বানিয়ে আপলোড করে, এজেন্ট যাচাই করে। প্রজেক্ট/ইঞ্জিন কোড চালু নয়।

### মেয়ে পার্টস শিট যাচাই (1223x1286, আসল স্বচ্ছতা আছে)
ভালো: স্টাইল মিলেছে; 8 মুখ, চুল, ওড়না, হাতের ভঙ্গি, হাতা।
সমস্যা: মাথায় নাক নেই; চোখের মণি আলাদা নয়; কামিজে হাতা, ওড়না, গলা জোড়া (দ্বিগুণ হবে); সামনের চুলে কান; সামনের দুই পা জোড়া; অংশগুলোর স্কেল আলাদা হতে পারে। জোড়া লাগিয়ে পরীক্ষা এখনো হয়নি।

### সংশোধনী প্রম্পট (পার্টস শিট ও রেফারেন্স সহ দিতে হবে)
Fix this parts sheet, keep the same character, style and transparent background. Torso dress with NO sleeves, NO dupatta, NO neck. Head with nose and ears, no other features. Front hair without ears. Eye whites with lids, and irises as separate parts. Left leg and right leg as two separate parts with shoes. Same scale for all parts, clear space between parts, no text.

### ছবি ফাইল
এজেন্ট ছবি রিপোতে তুলতে পারেনি। Sajib GitHub-এ notes/serious-update/refs/ ফোল্ডারে 1000173497.png, 1000173498.jpg, 1000173499.png আপলোড করবে। নতুন সেশনে ফোল্ডার খালি হলে তার কাছে চাও।
(বাতিল: ছবি রিপোতে লাগবে না; Sajib নতুন সেশনে আপলোড করবে।)

## Sajib-এর স্থায়ী নিয়ম (12-29, প্রতি এজেন্ট মানবে)
- প্রতি ধাপের পর নোট আপডেট: কী করা হলো, কতটুকু, কী বাকি। কোড dev ব্রাঞ্চে রাখো যাতে পরের এজেন্ট সব পায়।
- Sajib 'ক্যারেক্টার রেডি' না বলা পর্যন্ত ক্যারেক্টার রেডি ধরবে না।
- প্রতিটি অংশ আলাদা, যাতে সহজে ও মসৃণভাবে নড়ানো যায়।
- আগে দেওয়া অংশ আবার চাইবে না; শুধু বাকি অংশের প্রম্পট।

## অবস্থা (12-29 সকাল)
- দুই পার্টস শিট (1000173499, 1000173500) পাওয়া গেছে।
- v2 কোড আবার বানিয়ে সেভ: assemble-girl-v2.py (স্থির ছবি; নড়াচড়া পরীক্ষা হয়নি)। Sajib-এর মতামত বাকি।
- নড়াচড়ার জন্য বাকি যাচাই: কবজি, হাঁটু, গোড়ালি কোডে কেটে জোড় ঠিক থাকে কি না; না থাকলে তবেই নতুন অংশ চাও।

## v3 (12-29 সকাল)
- নতুন দুই শিট পাওয়া গেছে, স্বচ্ছতা ঠিক: 1000173502.png (মুখ), 1000173503.png (হাত, গয়না, ব্যাগ, ওড়না)।
- assemble-girl-v3.py: স্থির ছবি + happy/sad/angry। শিটের নিচে আলাদা লেয়ার: চোখের সাদা, মণি, ভ্রু, নাক, মুখ।
- বাকি: ওড়না bib-এর মতো দেখায় (বসানো ঠিক করতে হবে); নতুন হাতের ভঙ্গি ও ব্যাগ এখনো বসানো হয়নি; নড়াচড়া পরীক্ষা হয়নি।
- Sajib-এর ক্রম: আগে এক ড্রেসে সব নড়াচড়া সম্পূর্ণ, তারপর নানা জামাকাপড় ও স্টাইল।

## v4 (12-29): আসল রেফারেন্সের সাথে মেলানো
- Sajib: v3-তে গলা চিকন, দুই হাত দুই রকম; শরীরের গড়ন 1000173497.png-এর সাথে মিলতে হবে। প্রতি ভার্সন রেফারেন্সের পাশে রেখে মিলিয়ে দেখো।
- assemble-girl-v4.py: ছোট মাথা (K .73), মোটা গলা, দুই হাত একই (mirror), কোডে আঁকা তেরছা ওড়না।
- বাকি: ওড়না চ্যাপ্টা; হাত এখন এক টুকরা (নড়ানোর আগে কনুই, কবজিতে ভাগ); কামিজের কোমরের সেলাই নেই। Sajib-এর মতামত বাকি।

## নড়াচড়ার অংশের প্রম্পট (12-29, ছবি বাকি; রেফারেন্স শিট সাথে)
A (শরীর, আগে): Transparent background. Exploded paper-doll parts of the female front view in the attached reference, same proportions, same scale, same outline and shading. Each part separate with space, rounded hidden overlap at every joint, no text: neck; upper dress (bodice) without sleeves; lower skirt of the dress; left and right upper arm with sleeve; left and right forearm; left and right hand relaxed; left and right thigh; left and right lower leg; left and right foot with shoe.
B (চুল, ওড়না): Transparent background, same girl and style as the reference. Separate parts, no body, no face, no text: back hair; front hair left side; front hair right side; bangs; 4 loose hair locks; dupatta front diagonal piece exactly as worn in the front view; dupatta hanging tail.
C (কথার মুখ): Transparent background, same girl and style. 10 separate mouth shapes, same size, front view, no text: closed; M B P; A; E; I; O; U; F V; L; smiling talk.

## v5 (12-29): জোড়ালাগানো পুতুল + প্রথম নড়াচড়া
- প্রম্পট A, B, C-র ছবি এসেছে: 1000173504 (শরীর), 505 (চুল, ওড়না), 506 (১০ মুখ)। ছবি রিপোতে নেই; Sajib আবার আপলোড করবে: 1000173497, 499, 500, 502-506।
- rig-girl-v5.py still|video: কনুই, কবজি, চোখের পলক, মুখ, হাত নাড়া, শ্বাস, চুলের দোল; ৬ সেকেন্ড নীরব ক্লিপ।
- বাকি: ওড়না U-আকার (রেফারেন্সে তেরছা); হাঁটা/হাঁটু পরীক্ষা হয়নি; মুখ শব্দের সাথে মেলানো নয়; Sajib-এর মতামত বাকি।

## এখনকার অবস্থা (12-29 সকাল 08:45) - নতুন এজেন্ট এখান থেকে পড়ো
Sajib-এর সিদ্ধান্ত: আগে শরীর (আসল ছবির মাপে), তারপর নড়াচড়া, শেষে পোশাক। সে না চাইলে ভিডিও রেন্ডার নয়। প্রতি ছবি 1000173497.png-এর পাশে রেখে মেলাও।

অগ্রগতি:
- হয়েছে: মুখ, চুল, হাত, পা, পোশাকের পার্টস শিট; v2-v4 স্থির জোড়া; v5 নড়াচড়া পরীক্ষা (Sajib: খুব বাজে; কামিজের গড়ন ভুল, নড়াচড়া শক্ত)।
- v6: body-girl-v6.py = ঢাকা বডিস্যুট পরা বেস শরীর, নিজের কোডে আঁকা, ১১টি আলাদা অংশ। rig-girl-v5.py পাশে লাগে। Sajib-এর পাস বাকি।
- বাকি: শরীর পাস > জোড় ও নড়াচড়া (কাঁধ, কনুই, কবজি, কোমর, হাঁটু) > পোশাক বসানো > তেরছা ওড়না (নতুন ছবি লাগবে) > পাশের দৃশ্য পরে।
- শিট (রিপোতে নেই, Sajib আপলোড করবে): 1000173497, 499, 500, 502-506।

## v7 (12-29)
- Sajib: v6 বেশি লম্বা, মুখ/চোখ আসলের মতো নয়। body-girl-v7.py: পা ছোট, চোখ ছোট ও গাঢ়, মুখের অংশ রেফারেন্সের মাপে, সামনের চুল এক টুকরা (1000173500)। পাস বাকি।
- মুখ হুবহু মেলাতে রেফারেন্স মুখের বড় সামনের শিট লাগতে পারে।

## প্রস্তাব (12-29 08:47, Sajib-এর সম্মতি বাকি): এক মাস্টার ছবি থেকে কাটা
আলাদা জেনারেশনের পার্টস স্টাইলে মেলে না। তাই: মেয়ের সামনের বড় এক ছবি নাও, কোডে সেটাই কেটে লেয়ার করো।
1) Redraw only the female front view from the attached reference, very large, full body, exactly the same face, hair, proportions, outfit and style. Arms slightly away from the body. Plain transparent background, no text.
2) Same image, same size and position, but remove only the dupatta. Change nothing else.

## সেশন শেষ (12-29, লিমিট 94%)
- assembled-v2 দেখেছে: আরও উন্নতি ও ডিটেল চাই, এখনো যথেষ্ট ডিটেল নয়। নম্বর দেয়নি। v2 মাপ project session notes-এ।
- সব এক্সট্রা লাইব্রেরিতে: কানের দুল, হাসি/স্মাইল, গাল লাল, ইত্যাদি।
- GPT ছবি সীমিত: পরের প্রম্পটে এক ছবিতেই বাকি সব অংশ; আগে বানানো অংশ আবার নয়।

### বর্তমান প্রম্পট, ২ ছবি (রেফারেন্স + দুই পার্টস শিট সহ; ছবি বাকি)
(Sajib 12-29: v2 ছবি ঠিক আছে, আরও ডিটেল চাই।)

1) One high-resolution sheet, transparent background, same girl as the attached reference and parts sheets, same clean outlines and soft cel shading. Do not redraw any existing part. Draw each item large and separate with clear space, no text: small nose with soft shadow (front); left and right eye whites with eyelids and lashes, without irises; half-closed eyes; wink; sad eyebrows; angry eyebrows; mouths: sad, angry, pout, closed lips; lips in 3 colors; soft cheek blush; tears; sweat drop.

2) One high-resolution sheet, transparent background, same girl as the attached reference and parts sheets, same clean outlines and soft cel shading. Do not redraw any existing part. Draw each item large and separate with clear space, no text: hands with wrists: holding a book, waving, thumbs up, clapping; small pink flower earrings like the reference; 2 other earring pairs; hair clip; bangles; thin necklace; shoulder bag; white dupatta draped around neck and shoulders with soft folds, without the dress or body.

## নড়াচড়ার পদ্ধতি (12-29, Sajib: শুরু থেকেই নড়াচড়ার জন্য পরিকল্পনা)
- লক্ষ্য: রোবোটিক নয়, অ্যানিমের মতো মসৃণ হাত ও শরীর (আসল অ্যানিমের সমান মানের কথা দেওয়া হয়নি)।
- হাড় + mesh: হাত ও পা-তে কনুই/হাঁটু mesh-এ বাঁকে; কবজি, গলা, কাঁধ আলাদা অংশ, জোড়ের নিচে বাড়তি আঁকা। চুল, ওড়না, ঘের দেরিতে দোলে। IK, প্রস্তুতি ও রেশ।
- পাস হওয়া নড়াচড়া motion library-তে জমা হবে। পাস: Sajib-এর চোখে 8+।
- প্রথম পরীক্ষা: arm-mesh-test.py (৪ সে. হাত নাড়া; 503, 504 শিট)। জানা সমস্যা: কনুইয়ের ভেতরে ছোট খাঁজ, কবজির জোড়, মাথা নেই। Sajib-এর মতামত বাকি।
- ২-৩ চেষ্টায় পাস না হলে পদ্ধতি বদল (যেমন Rive যাচাই)।

## Sajib-এর পছন্দ-অপছন্দের খাতা (নতুন এজেন্ট আগে এটা পড়ো; প্রতি মতামতের পর এখানে যোগ করো)
| কী দেখানো হলো | Sajib যা বলল |
|---|---|
| আগের 39 সে. ভোকাবুলারি ভিডিও | খারাপ: রোবোটিক, বাঁকা হাঁটু, নলের মতো হাত, একই হাসি, পা স্পষ্ট নয়, চরিত্র দেখতে খারাপ |
| প্রথম নমুনা (character-sample.py) | 3/10। মুখ চলনসই; শরীর, জামা, প্যান্ট, জুতা, হাত সবচেয়ে রোবোটিক |
| রেফারেন্স শিট 1000173497.png | এটাই Master Reference |
| v2 স্থির জোড়া | ছবি ঠিক আছে, আরও ডিটেল চাই |
| v3 | গলা চিকন, দুই হাত দুই রকম, গড়ন রেফারেন্সের মতো নয় |
| v5 নড়াচড়া | খুব বাজে: কামিজের গড়ন ভুল, নড়াচড়া শক্ত |
| v6 বেস শরীর | বেশি লম্বা, মুখ-চোখ আসলের মতো নয় |
| v7 | মতামত পাওয়া যায়নি |
| এক হাতের mesh ক্লিপ (arm-mesh-test.py) | আরও ভালো হতে হবে। নম্বর দেয়নি; কোন জায়গা ভালো/খারাপ লাগল এখনো বলেনি |

**12-29 চূড়ান্ত মত (হাতের ক্লিপ):** পুরোটাই খারাপ। cut-out/mesh পথে আর সময় না দেওয়ার প্রস্তাব: AI image-to-video (Wan 2.2 / AnimeGen I2V, Apache-2.0 বলে ওয়েবে পাওয়া; পরীক্ষা হয়নি) মাস্টার ছবি থেকে। Sajib-এর সম্মতি বাকি; GPU ব্যবহারের আগে জিজ্ঞেস করো।

**সে যা চায়:** আসল অ্যানিমের মতো মসৃণ হাত ও সব কিছুর নড়াচড়া, রোবোটিক নয়; 8-9/10 হলে পাস; রেফারেন্সের সাথে মিল; বেশি ডিটেল; অংশ আলাদা ও পোশাক বদলযোগ্য; আগে শরীর, তারপর নড়াচড়া, শেষে পোশাক; 'ক্যারেক্টার রেডি' সে-ই বলবে।
**এজেন্টের নিজের দেখা সমস্যা (ক্লিপ, শুধু স্থির ফ্রেম দেখে):** কনুইয়ের ভেতরে খাঁজ, কবজির জোড় দেখা যায়, তালু বদলের সময় ঝটকার ঝুঁকি, মাথা নেই।
**রিপোতে নেই:** ছবি/শিট ও ভিডিও ফাইল। শিট 1000173497, 499, 500, 502-506 Sajib-এর কাছে চাও।
